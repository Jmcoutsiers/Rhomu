"""
Ejecutor idempotente de migraciones SQL (FASE 1) para PostgreSQL local o remoto.
Lee credenciales desde variables de entorno o desde Rhomu/.env.local (nunca hardcodeadas).
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse


REPO_ROOT = Path(__file__).resolve().parents[2]
MIGRATIONS_DIR = REPO_ROOT / "database" / "migrations"
ENV_LOCAL_PATH = REPO_ROOT / ".env.local"
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}


def load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def find_psql() -> str:
    found = shutil.which("psql")
    if found:
        return found
    default_win = Path(r"C:\Program Files\PostgreSQL\18\bin\psql.exe")
    if default_win.exists():
        return str(default_win)
    raise FileNotFoundError("No se encontró psql en PATH ni en C:\\Program Files\\PostgreSQL\\18\\bin\\psql.exe")


def get_connection_params(override_url: str | None = None) -> dict[str, str]:
    load_env_file(ENV_LOCAL_PATH)
    admin_url = override_url or os.environ.get("DATABASE_ADMIN_URL") or os.environ.get("DATABASE_URL")
    if admin_url:
        parsed = urlparse(admin_url)
        host = parsed.hostname or "127.0.0.1"
        qs = parse_qs(parsed.query)
        sslmode = (qs.get("sslmode") or [""])[0]
        if not sslmode:
            sslmode = "prefer" if host in LOCAL_HOSTS else "require"
        return {
            "host": host,
            "port": str(parsed.port or 5432),
            "user": unquote(parsed.username or "postgres"),
            "password": unquote(parsed.password or ""),
            "dbname": (parsed.path or "/rhomu_dev").lstrip("/") or "rhomu_dev",
            "sslmode": sslmode,
        }
    host = os.environ.get("PGHOST", "127.0.0.1")
    return {
        "host": host,
        "port": os.environ.get("PGPORT", "5432"),
        "user": os.environ.get("PGUSER", "postgres"),
        "password": os.environ.get("PGPASSWORD", ""),
        "dbname": os.environ.get("PGDATABASE", "rhomu_dev"),
        "sslmode": os.environ.get("PGSSLMODE", "prefer" if host in LOCAL_HOSTS else "require"),
    }


def run_psql(psql: str, conn: dict[str, str], args: list[str], dbname: str | None = None) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    if conn["password"]:
        env["PGPASSWORD"] = conn["password"]
    if conn.get("sslmode"):
        env["PGSSLMODE"] = conn["sslmode"]
    cmd = [
        psql,
        "-h", conn["host"],
        "-p", conn["port"],
        "-U", conn["user"],
        "-d", dbname or conn["dbname"],
        "-v", "ON_ERROR_STOP=1",
        *args,
    ]
    return subprocess.run(cmd, env=env, text=True, capture_output=True, encoding="utf-8", errors="replace")


def ensure_database_exists(psql: str, conn: dict[str, str]) -> None:
    target_db = conn["dbname"]
    # En Supabase la base por defecto ya es 'postgres' y no requiere/permite CREATE DATABASE
    if target_db == "postgres":
        print("Usando base de datos existente 'postgres'.")
        return

    check = run_psql(
        psql,
        conn,
        ["-tAc", f"SELECT 1 FROM pg_database WHERE datname = '{target_db}';"],
        dbname="postgres",
    )
    if check.returncode != 0:
        print(check.stderr, file=sys.stderr)
        sys.exit(check.returncode)

    if check.stdout.strip() != "1":
        print(f"Creando base de datos '{target_db}'...")
        created = run_psql(
            psql,
            conn,
            ["-c", f'CREATE DATABASE "{target_db}" ENCODING \'UTF8\';'],
            dbname="postgres",
        )
        if created.returncode != 0:
            print(created.stderr, file=sys.stderr)
            sys.exit(created.returncode)
        print(f"Base de datos '{target_db}' creada.")
    else:
        print(f"Base de datos '{target_db}' ya existe.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Aplica migraciones SQL 001..009 de forma idempotente.")
    parser.add_argument("--url", help="URL PostgreSQL administrativa (sobreescribe DATABASE_ADMIN_URL).")
    args = parser.parse_args()

    psql = find_psql()
    conn = get_connection_params(override_url=args.url)

    if not conn["password"]:
        print(
            "ERROR: No se encontró contraseña de PostgreSQL. Configurá DATABASE_ADMIN_URL o PGPASSWORD en Rhomu/.env.local.",
            file=sys.stderr,
        )
        sys.exit(1)

    ensure_database_exists(psql, conn)

    migration_files = sorted(MIGRATIONS_DIR.glob("*.sql"))
    if not migration_files:
        print(f"No se encontraron migraciones en {MIGRATIONS_DIR}", file=sys.stderr)
        sys.exit(1)

    for sql_file in migration_files:
        print(f"Aplicando {sql_file.name}...")
        res = run_psql(psql, conn, ["-f", str(sql_file)])
        if res.returncode != 0:
            print(f"ERROR en {sql_file.name}:\n{res.stderr}", file=sys.stderr)
            sys.exit(res.returncode)
        if res.stderr.strip():
            print(res.stderr.strip())

    print(f"OK: {len(migration_files)} migraciones aplicadas exitosamente en '{conn['dbname']}'.")


if __name__ == "__main__":
    main()
