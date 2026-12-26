"""
Abstracción de almacenamiento de imágenes procesadas en WebP.
- LocalWebStorage: escribe en Rhomu/public/images/products/<codigo>/<archivo>.webp
  y devuelve URL relativa /images/products/<codigo>/<archivo>.webp para pruebas en local.
- SupabaseStorageBackend: sube, elimina y verifica imágenes WebP directamente contra
  Supabase Storage REST API usando únicamente la librería estándar de Python.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


class ImageStorageBackend(ABC):
    @abstractmethod
    def save_product_webp(self, producto_codigo: str, filename: str, webp_bytes: bytes) -> str:
        """Guarda un archivo WebP de producto y devuelve su URL pública."""

    @abstractmethod
    def save_brand_webp(self, filename: str, webp_bytes: bytes) -> str:
        """Guarda un archivo WebP de marca/categoría y devuelve su URL pública."""

    @abstractmethod
    def delete_by_url(self, url: str) -> bool:
        """Elimina el archivo almacenado si corresponde. Devuelve True si se eliminó."""

    @abstractmethod
    def resolve_local_preview_path(self, url: str) -> Path | None:
        """Devuelve el Path local para previsualizar en PySide6 si está disponible en disco."""

    def fetch_remote_preview_bytes(self, url: str, timeout: float = 5.0) -> bytes | None:
        """Descarga los bytes de una URL pública (http/https) para previsualización en PySide6."""
        return None


class LocalWebStorage(ImageStorageBackend):
    def __init__(self, products_dir: Path, public_root: Path | None = None) -> None:
        self.products_dir = products_dir
        # Si products_dir es .../public/images/products, public_root es .../public
        self.public_root = public_root or products_dir.parents[1]

    def save_product_webp(self, producto_codigo: str, filename: str, webp_bytes: bytes) -> str:
        target_dir = self.products_dir / producto_codigo
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / filename
        target_path.write_bytes(webp_bytes)
        return f"/images/products/{producto_codigo}/{filename}"

    def save_brand_webp(self, filename: str, webp_bytes: bytes) -> str:
        target_dir = self.public_root / "images" / "categories"
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / filename
        target_path.write_bytes(webp_bytes)
        return f"/images/categories/{filename}"

    def delete_by_url(self, url: str) -> bool:
        local_path = self.resolve_local_preview_path(url)
        if local_path and local_path.exists() and local_path.is_file():
            try:
                local_path.unlink()
                return True
            except OSError:
                return False
        return False

    def resolve_local_preview_path(self, url: str) -> Path | None:
        if not url or not url.startswith("/images/"):
            return None
        rel = url.lstrip("/")
        candidate = (self.public_root / rel).resolve()
        try:
            candidate.relative_to(self.public_root.resolve())
        except ValueError:
            return None
        return candidate if candidate.exists() else None


class SupabaseStorageBackend(ImageStorageBackend):
    """
    Cliente REST liviano para Supabase Storage (sin dependencias externas).
    Compatible tanto con claves legacy `service_role` JWT como con nuevas claves `sb_secret_...`.
    """

    _preview_cache: dict[str, bytes] = {}

    def __init__(
        self,
        supabase_url: str,
        service_key: str,
        bucket: str = "products",
        timeout: float = 20.0,
    ) -> None:
        self.supabase_url = (supabase_url or "").strip().rstrip("/")
        self.service_key = (service_key or "").strip()
        self.bucket = (bucket or "products").strip().strip("/")
        self.timeout = timeout

    def _validate_config(self) -> None:
        if not self.supabase_url or not self.supabase_url.startswith(("http://", "https://")):
            raise RuntimeError(
                "Falta configurar la URL de Supabase (ej: https://tu-proyecto.supabase.co) en Configuración."
            )
        if not self.service_key:
            raise RuntimeError(
                "Falta configurar la Secret Key / Service Role Key de Supabase en Configuración."
            )
        if not self.bucket:
            raise RuntimeError("Falta configurar el nombre del bucket de Supabase Storage en Configuración.")

    def _auth_headers(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self.service_key}",
            "apikey": self.service_key,
        }
        if extra:
            headers.update(extra)
        return headers

    def _encode_object_path(self, object_path: str) -> str:
        clean = object_path.lstrip("/")
        return "/".join(urllib.parse.quote(part, safe="") for part in clean.split("/"))

    def public_url_for(self, object_path: str) -> str:
        encoded_bucket = urllib.parse.quote(self.bucket, safe="")
        encoded_path = self._encode_object_path(object_path)
        return f"{self.supabase_url}/storage/v1/object/public/{encoded_bucket}/{encoded_path}"

    def _translate_http_error(self, exc: urllib.error.HTTPError, action: str) -> RuntimeError:
        body = ""
        try:
            body = exc.read().decode("utf-8", errors="replace")[:300]
        except Exception:
            pass
        if exc.code in (401, 403):
            return RuntimeError(
                f"Supabase Storage rechazó las credenciales al {action} (HTTP {exc.code}). "
                f"Verificá la Secret Key / Service Role Key en Configuración. Detalle: {body}"
            )
        if exc.code == 404:
            return RuntimeError(
                f"No se encontró el bucket '{self.bucket}' o el recurso al {action} (HTTP 404). "
                f"Creá el bucket público '{self.bucket}' en Supabase Storage. Detalle: {body}"
            )
        return RuntimeError(f"Error de Supabase Storage al {action} (HTTP {exc.code}): {body}")

    def _upload_webp(self, object_path: str, webp_bytes: bytes) -> str:
        self._validate_config()
        encoded_bucket = urllib.parse.quote(self.bucket, safe="")
        encoded_path = self._encode_object_path(object_path)
        endpoint = f"{self.supabase_url}/storage/v1/object/{encoded_bucket}/{encoded_path}"

        req = urllib.request.Request(
            endpoint,
            data=webp_bytes,
            method="POST",
            headers=self._auth_headers(
                {
                    "Content-Type": "image/webp",
                    "x-upsert": "true",
                    "cache-control": "max-age=3600",
                }
            ),
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                resp.read()
        except urllib.error.HTTPError as exc:
            raise self._translate_http_error(exc, f"subir '{object_path}'") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"No se pudo conectar con Supabase Storage ({endpoint}): {exc.reason}") from exc

        public_url = self.public_url_for(object_path)
        # Actualizar caché de previsualización en memoria
        self._preview_cache[public_url] = webp_bytes
        return public_url

    def save_product_webp(self, producto_codigo: str, filename: str, webp_bytes: bytes) -> str:
        return self._upload_webp(f"{producto_codigo}/{filename}", webp_bytes)

    def save_brand_webp(self, filename: str, webp_bytes: bytes) -> str:
        return self._upload_webp(f"_marca/{filename}", webp_bytes)

    def _extract_object_path(self, url: str) -> str | None:
        if not url or not self.supabase_url:
            return None
        encoded_bucket = urllib.parse.quote(self.bucket, safe="")
        prefix = f"{self.supabase_url}/storage/v1/object/public/{encoded_bucket}/"
        if not url.startswith(prefix):
            return None
        raw_path = url[len(prefix) :].split("?", 1)[0]
        decoded = urllib.parse.unquote(raw_path).lstrip("/")
        return decoded or None

    def delete_by_url(self, url: str) -> bool:
        object_path = self._extract_object_path(url)
        if not object_path:
            return False
        self._validate_config()
        encoded_bucket = urllib.parse.quote(self.bucket, safe="")
        endpoint = f"{self.supabase_url}/storage/v1/object/{encoded_bucket}"
        payload = json.dumps({"prefixes": [object_path]}).encode("utf-8")
        req = urllib.request.Request(
            endpoint,
            data=payload,
            method="DELETE",
            headers=self._auth_headers({"Content-Type": "application/json"}),
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                resp.read()
            self._preview_cache.pop(url, None)
            return True
        except urllib.error.HTTPError:
            return False
        except urllib.error.URLError:
            return False

    def test_bucket(self) -> dict[str, Any]:
        """Verifica conexión, autenticación y estado público del bucket configurado."""
        self._validate_config()
        encoded_bucket = urllib.parse.quote(self.bucket, safe="")
        endpoint = f"{self.supabase_url}/storage/v1/bucket/{encoded_bucket}"
        req = urllib.request.Request(
            endpoint,
            method="GET",
            headers=self._auth_headers({"Accept": "application/json"}),
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                return json.loads(raw) if raw.strip() else {"name": self.bucket}
        except urllib.error.HTTPError as exc:
            raise self._translate_http_error(exc, f"verificar el bucket '{self.bucket}'") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"No se pudo conectar con Supabase Storage ({endpoint}): {exc.reason}") from exc

    def resolve_local_preview_path(self, url: str) -> Path | None:
        return None

    def fetch_remote_preview_bytes(self, url: str, timeout: float = 5.0) -> bytes | None:
        if not url or not url.startswith(("http://", "https://")):
            return None
        cached = self._preview_cache.get(url)
        if cached is not None:
            return cached
        req = urllib.request.Request(url, method="GET", headers={"Accept": "image/*"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read()
            if data:
                self._preview_cache[url] = data
            return data or None
        except Exception:
            return None
