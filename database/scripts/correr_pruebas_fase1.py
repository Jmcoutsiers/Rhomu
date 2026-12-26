"""
Ejecuta la batería de pruebas automatizadas de FASE 1 (database/tests/test_fase1.sql)
leyendo la conexión desde Rhomu/.env.local o variables de entorno.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from aplicar_migraciones import find_psql, get_connection_params, run_psql


REPO_ROOT = Path(__file__).resolve().parents[2]
TEST_SQL = REPO_ROOT / "database" / "tests" / "test_fase1.sql"


def main() -> None:
    parser = argparse.ArgumentParser(description="Ejecuta la batería de pruebas SQL (en ROLLBACK).")
    parser.add_argument("--url", help="URL PostgreSQL administrativa (sobreescribe DATABASE_ADMIN_URL).")
    args = parser.parse_args()

    psql = find_psql()
    conn = get_connection_params(override_url=args.url)
    if not conn["password"]:
        print("ERROR: Falta contraseña de PostgreSQL en Rhomu/.env.local.", file=sys.stderr)
        sys.exit(1)

    res = run_psql(psql, conn, ["-f", str(TEST_SQL)])
    if res.stdout.strip():
        print(res.stdout.strip())
    if res.stderr.strip():
        print(res.stderr.strip())
    if res.returncode != 0:
        sys.exit(res.returncode)


if __name__ == "__main__":
    main()
