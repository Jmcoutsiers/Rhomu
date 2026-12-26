"""
Procesador local de imágenes a WebP con Pillow:
- Corrige orientación EXIF (ImageOps.exif_transpose).
- Redimensiona lado mayor <= 1600 px manteniendo relación de aspecto.
- Ajusta calidad progresivamente (method=6) buscando objetivo < 300 KB.
- Calcula hash SHA-256 del resultado WebP para deduplicación en producto_imagenes.hash.
- Nunca modifica el archivo original.
"""

from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageOps

MAX_SIDE_PX = 1600
TARGET_MAX_BYTES = 300 * 1024  # 300 KB
QUALITY_STEPS: tuple[int, ...] = (85, 80, 75, 70, 65, 60, 55, 50, 45, 40)
FALLBACK_SIDES: tuple[int, ...] = (1280, 1024, 800)


@dataclass
class ProcessedImage:
    webp_bytes: bytes
    sha256: str
    width: int
    height: int
    quality_used: int
    size_bytes: int
    source_path: Path


def _encode_webp(img: Image.Image, quality: int) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="WEBP", quality=quality, method=6)
    return buf.getvalue()


def process_image_to_webp(
    source_path: Path,
    *,
    max_side: int = MAX_SIDE_PX,
    target_max_bytes: int = TARGET_MAX_BYTES,
) -> ProcessedImage:
    if not source_path.exists():
        raise FileNotFoundError(f"No se encontró la imagen origen: {source_path}")

    with Image.open(source_path) as raw_img:
        img = ImageOps.exif_transpose(raw_img)

        # Normalizar modo de color compatible con WebP
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            img = img.convert("RGBA")
        elif img.mode != "RGB":
            img = img.convert("RGB")

        # Redimensionar lado mayor <= max_side
        if max(img.size) > max_side:
            img.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)

        best_bytes = b""
        best_quality = QUALITY_STEPS[0]
        final_size = img.size

        for quality in QUALITY_STEPS:
            encoded = _encode_webp(img, quality)
            best_bytes = encoded
            best_quality = quality
            if len(encoded) <= target_max_bytes:
                break

        # Si sigue superando el tamaño objetivo (ej. foto con altísimo ruido), reducir resolución gradualmente
        if len(best_bytes) > target_max_bytes:
            for side in FALLBACK_SIDES:
                if max(img.size) <= side:
                    continue
                resized = img.copy()
                resized.thumbnail((side, side), Image.Resampling.LANCZOS)
                for quality in (65, 55, 45, 40):
                    encoded = _encode_webp(resized, quality)
                    best_bytes = encoded
                    best_quality = quality
                    final_size = resized.size
                    if len(encoded) <= target_max_bytes:
                        break
                if len(best_bytes) <= target_max_bytes:
                    break

    digest = hashlib.sha256(best_bytes).hexdigest()
    return ProcessedImage(
        webp_bytes=best_bytes,
        sha256=digest,
        width=final_size[0],
        height=final_size[1],
        quality_used=best_quality,
        size_bytes=len(best_bytes),
        source_path=source_path,
    )
