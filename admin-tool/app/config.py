"""
Gestión de configuración local (no sensible) y credenciales seguras (Windows Credential Manager vía keyring).
Nunca persiste contraseñas ni secretos en archivos JSON o código fuente.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Protocol
from urllib.parse import urlparse

import keyring
from keyring.errors import PasswordDeleteError

ADMIN_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ADMIN_ROOT.parent
DEFAULT_CONFIG_PATH = ADMIN_ROOT / "config.local.json"
DEFAULT_ENV_LOCAL_PATH = REPO_ROOT / ".env.local"
DEFAULT_LOCAL_IMAGES_DIR = REPO_ROOT / "public" / "images" / "products"
DEFAULT_BACKUP_DIR = ADMIN_ROOT / "backups"

KEYRING_SERVICE = "RhomuAdminTool"
KEY_DB_URL = "database_url"
KEY_REVALIDATE_SECRET = "revalidate_secret"
KEY_SUPABASE_URL = "supabase_url"
KEY_SUPABASE_KEY = "supabase_service_key"


class CredentialStore(Protocol):
    def get_password(self, service: str, key: str) -> str | None: ...
    def set_password(self, service: str, key: str, value: str) -> None: ...
    def delete_password(self, service: str, key: str) -> None: ...


class KeyringCredentialStore:
    def get_password(self, service: str, key: str) -> str | None:
        return keyring.get_password(service, key)

    def set_password(self, service: str, key: str, value: str) -> None:
        keyring.set_password(service, key, value)

    def delete_password(self, service: str, key: str) -> None:
        try:
            keyring.delete_password(service, key)
        except PasswordDeleteError:
            pass


@dataclass
class AppSettings:
    web_url: str = "http://127.0.0.1:3000"
    drive_folder: str = ""
    storage_mode: str = "local"  # "local" | "supabase"
    local_images_dir: str = str(DEFAULT_LOCAL_IMAGES_DIR)
    backup_dir: str = str(DEFAULT_BACKUP_DIR)
    supabase_bucket: str = "products"


class ConfigManager:
    def __init__(
        self,
        config_path: Path = DEFAULT_CONFIG_PATH,
        cred_store: CredentialStore | None = None,
        service_name: str = KEYRING_SERVICE,
    ) -> None:
        self.config_path = config_path
        self.cred_store: CredentialStore = cred_store or KeyringCredentialStore()
        self.service_name = service_name
        self.settings = self.load_settings()

    def load_settings(self) -> AppSettings:
        if not self.config_path.exists():
            return AppSettings()
        try:
            data = json.loads(self.config_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return AppSettings()
        defaults = asdict(AppSettings())
        merged = {k: data.get(k, v) for k, v in defaults.items()}
        return AppSettings(**merged)

    def save_settings(self, settings: AppSettings) -> None:
        self.settings = settings
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.config_path.write_text(
            json.dumps(asdict(settings), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def get_database_url(self) -> str:
        return (self.cred_store.get_password(self.service_name, KEY_DB_URL) or "").strip()

    def set_database_url(self, url: str) -> None:
        cleaned = url.strip()
        if cleaned:
            self.cred_store.set_password(self.service_name, KEY_DB_URL, cleaned)
        else:
            self.cred_store.delete_password(self.service_name, KEY_DB_URL)

    def get_revalidate_secret(self) -> str:
        return (self.cred_store.get_password(self.service_name, KEY_REVALIDATE_SECRET) or "").strip()

    def set_revalidate_secret(self, secret: str) -> None:
        cleaned = secret.strip()
        if cleaned:
            self.cred_store.set_password(self.service_name, KEY_REVALIDATE_SECRET, cleaned)
        else:
            self.cred_store.delete_password(self.service_name, KEY_REVALIDATE_SECRET)

    def get_supabase_url(self) -> str:
        return (self.cred_store.get_password(self.service_name, KEY_SUPABASE_URL) or "").strip()

    def set_supabase_url(self, url: str) -> None:
        cleaned = url.strip()
        if cleaned:
            self.cred_store.set_password(self.service_name, KEY_SUPABASE_URL, cleaned)
        else:
            self.cred_store.delete_password(self.service_name, KEY_SUPABASE_URL)

    def get_supabase_key(self) -> str:
        return (self.cred_store.get_password(self.service_name, KEY_SUPABASE_KEY) or "").strip()

    def set_supabase_key(self, key: str) -> None:
        cleaned = key.strip()
        if cleaned:
            self.cred_store.set_password(self.service_name, KEY_SUPABASE_KEY, cleaned)
        else:
            self.cred_store.delete_password(self.service_name, KEY_SUPABASE_KEY)

    def get_connection_badge_text(self) -> tuple[str, bool]:
        """Devuelve (texto_legible_sin_secretos, es_local)."""
        db_url = self.get_database_url()
        if not db_url:
            return "Sin configurar", True
        parsed = urlparse(db_url)
        host = parsed.hostname or "desconocido"
        port = parsed.port or 5432
        db_name = (parsed.path or "").lstrip("/") or "postgres"
        user = parsed.username or "?"
        is_local = host in {"127.0.0.1", "localhost", "::1"}
        env_tag = "LOCAL" if is_local else "REMOTO"
        return f"{env_tag} · {db_name} ({host}:{port}) · rol {user}", is_local

    def import_from_env_local(self, env_path: Path = DEFAULT_ENV_LOCAL_PATH) -> dict[str, bool]:
        """
        Lee valores de desarrollo desde Rhomu/.env.local y los guarda en Windows Credential Manager
        + config.local.json. Nunca imprime ni expone secretos.
        """
        if not env_path.exists():
            raise FileNotFoundError(f"No se encontró el archivo {env_path}")

        parsed_env: dict[str, str] = {}
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            parsed_env[k.strip()] = v.strip().strip('"').strip("'")

        imported = {"database_url": False, "revalidate_secret": False, "web_url": False}

        db_url = parsed_env.get("DATABASE_APP_ADMIN_URL", "").strip()
        if db_url:
            self.set_database_url(db_url)
            imported["database_url"] = True

        rev_secret = parsed_env.get("REVALIDATE_SECRET", "").strip()
        if rev_secret:
            self.set_revalidate_secret(rev_secret)
            imported["revalidate_secret"] = True

        site_url = parsed_env.get("NEXT_PUBLIC_SITE_URL", "").strip()
        if site_url:
            self.settings.web_url = site_url.rstrip("/")
            self.save_settings(self.settings)
            imported["web_url"] = True

        return imported
