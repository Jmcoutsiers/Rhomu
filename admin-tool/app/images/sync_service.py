"""
Servicio de sincronización de imágenes de productos (FASE 5):
Drive local -> conversión WebP (<300 KB, <=1600 px) -> deduplicación por SHA-256 ->
almacenamiento (LocalWebStorage / Supabase) -> persistencia en producto_imagenes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.db import DatabaseClient
from app.images.drive_scanner import DriveImageCandidate, ProductFolderScan
from app.images.processor import ProcessedImage, process_image_to_webp
from app.images.storage import ImageStorageBackend


@dataclass
class SyncProductResult:
    codigo: str
    uploaded: int = 0
    skipped_duplicates: int = 0
    errors: list[str] = field(default_factory=list)
    processed_details: list[dict[str, Any]] = field(default_factory=list)


def sync_single_image_file(
    *,
    db: DatabaseClient,
    storage: ImageStorageBackend,
    producto_id: Any,
    producto_codigo: str,
    source_path: Path,
    target_filename: str | None = None,
    order: int | None = None,
    make_cover_if_none: bool = True,
) -> tuple[bool, ProcessedImage, dict[str, Any] | None]:
    """
    Procesa una imagen individual a WebP, verifica duplicado por SHA-256 y la guarda.
    Devuelve (fue_nueva_o_subida, processed_image, row_bd_o_None_si_duplicada).
    """
    processed = process_image_to_webp(source_path)
    existing = db.list_imagenes(producto_id)
    existing_hashes = {img["hash"]: img for img in existing if img.get("hash")}

    if processed.sha256 in existing_hashes:
        # Ya existe exactamente esta imagen en BD -> evitar duplicado
        return False, processed, existing_hashes[processed.sha256]

    has_cover = any(bool(img.get("es_portada")) for img in existing)
    assigned_order = order if order is not None else (max((int(i["orden"]) for i in existing), default=0) + 1)
    filename = target_filename or f"{producto_codigo}_{assigned_order:02d}.webp"

    # Evitar colisión de nombre de archivo (agnóstico del backend: local o Supabase Storage)
    existing_urls = {img["url"].split("?", 1)[0] for img in existing}
    base_stem = Path(filename).stem
    suffix_counter = 2
    candidate_filename = filename
    while any(u.endswith(f"/{producto_codigo}/{candidate_filename}") for u in existing_urls):
        candidate_filename = f"{base_stem}_{suffix_counter}.webp"
        suffix_counter += 1

    url = storage.save_product_webp(producto_codigo, candidate_filename, processed.webp_bytes)
    es_portada = make_cover_if_none and not has_cover

    row = db.add_or_update_imagen(
        producto_id=producto_id,
        url=url,
        orden=assigned_order,
        es_portada=es_portada,
        file_hash=processed.sha256,
    )
    return True, processed, row


def sync_product_folder(
    *,
    db: DatabaseClient,
    storage: ImageStorageBackend,
    producto_id: Any,
    folder_scan: ProductFolderScan,
) -> SyncProductResult:
    result = SyncProductResult(codigo=folder_scan.codigo)
    candidates: list[DriveImageCandidate] = sorted(folder_scan.candidates, key=lambda c: c.suggested_order)

    for cand in candidates:
        try:
            uploaded, processed, _row = sync_single_image_file(
                db=db,
                storage=storage,
                producto_id=producto_id,
                producto_codigo=folder_scan.codigo,
                source_path=cand.source_path,
                target_filename=cand.target_filename,
                order=cand.suggested_order,
                make_cover_if_none=not cand.is_dark,
            )
            if uploaded:
                result.uploaded += 1
            else:
                result.skipped_duplicates += 1
            result.processed_details.append(
                {
                    "source": cand.source_path.name,
                    "target": cand.target_filename,
                    "uploaded": uploaded,
                    "kb": round(processed.size_bytes / 1024, 1),
                    "dims": f"{processed.width}x{processed.height}",
                    "quality": processed.quality_used,
                    "sha256": processed.sha256[:12],
                }
            )
        except Exception as exc:
            result.errors.append(f"{cand.source_path.name}: {exc}")

    return result
