"""
Escáner de carpeta local sincronizada de Google Drive.
Regla estricta: NUNCA modifica, renombra ni borra archivos originales en Drive.

Estructura esperada:
  <carpeta_drive>/
    <codigo>/
      <codigo>_01.jpg        (o .jpeg / .png / .webp)
      <codigo>_01_dark.jpg   (opcional: versión oscura emparejada con _01)
      <codigo>_02.jpg
    _marca/                  (opcional: banners, imágenes de categorías)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

SUPPORTED_IMAGE_EXTS: set[str] = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
BRAND_FOLDER_NAME = "_marca"


@dataclass
class DriveImageCandidate:
    producto_codigo: str
    source_path: Path
    suggested_order: int
    target_filename: str  # Ej: lampara016_01.webp o lampara016_01_dark.webp
    conforms_naming: bool
    diagnostic: str = ""
    is_dark: bool = False


@dataclass
class ProductFolderScan:
    codigo: str
    folder_path: Path
    candidates: list[DriveImageCandidate] = field(default_factory=list)
    non_conforming_count: int = 0


@dataclass
class DriveScanReport:
    root_folder: Path
    matched_products: dict[str, ProductFolderScan] = field(default_factory=dict)
    missing_product_folders: list[str] = field(default_factory=list)
    unmatched_folders: list[str] = field(default_factory=list)
    brand_images: list[Path] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def scan_drive_folder(drive_root: Path, known_product_codes: list[str]) -> DriveScanReport:
    if not drive_root.exists() or not drive_root.is_dir():
        raise FileNotFoundError(f"La carpeta de Drive no existe o no es un directorio: {drive_root}")

    report = DriveScanReport(root_folder=drive_root)
    known_set = set(known_product_codes)
    # Mapa case-insensitive para sugerencias claras si el usuario escribió distinto case
    known_lower = {c.lower(): c for c in known_product_codes}

    subdirs = {p.name: p for p in drive_root.iterdir() if p.is_dir() and not p.name.startswith(".")}

    # 1. Carpeta opcional _marca
    brand_dir = subdirs.get(BRAND_FOLDER_NAME)
    if brand_dir is not None:
        report.brand_images = sorted(
            [p for p in brand_dir.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED_IMAGE_EXTS],
            key=lambda p: p.name.lower(),
        )

    # 2. Carpetas de productos conocidas
    for codigo in sorted(known_product_codes):
        folder = subdirs.get(codigo)
        if folder is None:
            report.missing_product_folders.append(codigo)
            continue

        light_pattern = re.compile(rf"^{re.escape(codigo)}_(\d+)$")
        dark_numbered_pattern = re.compile(rf"^{re.escape(codigo)}(?:_|-)(\d+)(?:_|-)dark$", re.IGNORECASE)
        dark_cover_pattern = re.compile(rf"^{re.escape(codigo)}(?:_|-)dark$", re.IGNORECASE)
        files = sorted(
            [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED_IMAGE_EXTS],
            key=lambda p: p.name.lower(),
        )

        conforming: list[tuple[int, Path]] = []
        dark_conforming: list[tuple[int, Path, bool]] = []
        non_conforming: list[Path] = []
        for f in files:
            m_light = light_pattern.match(f.stem)
            if m_light:
                conforming.append((int(m_light.group(1)), f))
                continue
            m_dark_num = dark_numbered_pattern.match(f.stem)
            if m_dark_num:
                strict_ok = f.stem == f"{codigo}_{int(m_dark_num.group(1)):02d}_dark"
                dark_conforming.append((int(m_dark_num.group(1)), f, strict_ok))
                continue
            if dark_cover_pattern.match(f.stem):
                dark_conforming.append((1, f, False))
                continue
            non_conforming.append(f)

        conforming.sort(key=lambda item: (item[0], item[1].name.lower()))
        dark_conforming.sort(key=lambda item: (item[0], item[1].name.lower()))
        scan = ProductFolderScan(codigo=codigo, folder_path=folder)

        used_orders: set[int] = set()
        next_order = 1
        for num, f in conforming:
            order = num if num >= 1 and num not in used_orders else next_order
            used_orders.add(order)
            next_order = max(used_orders) + 1
            scan.candidates.append(
                DriveImageCandidate(
                    producto_codigo=codigo,
                    source_path=f,
                    suggested_order=order,
                    target_filename=f"{codigo}_{order:02d}.webp",
                    conforms_naming=True,
                    diagnostic="OK",
                    is_dark=False,
                )
            )

        for f in non_conforming:
            while next_order in used_orders:
                next_order += 1
            order = next_order
            used_orders.add(order)
            next_order += 1
            proposed_drive_name = f"{codigo}_{order:02d}{f.suffix.lower()}"
            scan.non_conforming_count += 1
            scan.candidates.append(
                DriveImageCandidate(
                    producto_codigo=codigo,
                    source_path=f,
                    suggested_order=order,
                    target_filename=f"{codigo}_{order:02d}.webp",
                    conforms_naming=False,
                    diagnostic=(
                        f"Nombre fuera de convención ('{f.name}'). "
                        f"Sugerencia en Drive: '{proposed_drive_name}'. "
                        f"Se procesará como '{codigo}_{order:02d}.webp' sin tocar tu original."
                    ),
                    is_dark=False,
                )
            )

        used_dark_slots: set[int] = set()
        for slot, f, strict_ok in dark_conforming:
            assigned_slot = slot if slot >= 1 and slot not in used_dark_slots else (max(used_dark_slots, default=0) + 1)
            used_dark_slots.add(assigned_slot)
            target_name = f"{codigo}_{assigned_slot:02d}_dark.webp"
            scan.candidates.append(
                DriveImageCandidate(
                    producto_codigo=codigo,
                    source_path=f,
                    suggested_order=100 + assigned_slot,
                    target_filename=target_name,
                    conforms_naming=True,
                    diagnostic="OK (modo oscuro)" if strict_ok else f"OK (modo oscuro -> '{target_name}')",
                    is_dark=True,
                )
            )

        if not files:
            report.warnings.append(f"La carpeta '{codigo}/' existe en Drive pero no contiene imágenes compatibles.")
        report.matched_products[codigo] = scan

    # 3. Carpetas en Drive que no coinciden con ningún producto de la BD
    for dir_name in sorted(subdirs):
        if dir_name == BRAND_FOLDER_NAME or dir_name in known_set:
            continue
        report.unmatched_folders.append(dir_name)
        suggestion = known_lower.get(dir_name.lower())
        if suggestion:
            report.warnings.append(
                f"La carpeta '{dir_name}/' difiere en mayúsculas/minúsculas del código '{suggestion}' en la BD."
            )
        else:
            report.warnings.append(
                f"La carpeta '{dir_name}/' en Drive no corresponde a ningún producto registrado en la BD."
            )

    return report
