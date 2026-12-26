r"""
Migrador idempotente de imágenes WebP locales (Rhomu/public/images/products/...)
hacia Supabase Storage, actualizando las URLs en public.producto_imagenes.

Uso (desde raíz del repo Rhomu):
  admin-tool\.venv\Scripts\python.exe database\scripts\migrar_imagenes_a_supabase.py \
    --db-url "postgresql://admin_app.<ref>:PASS@aws-0-sa-east-1.pooler.supabase.com:5432/postgres" \
    --supabase-url "https://<ref>.supabase.co" \
    --supabase-key "sb_secret_..." \
    --bucket products \
    --dry-run
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
ADMIN_ROOT = REPO_ROOT / "admin-tool"
PUBLIC_ROOT = REPO_ROOT / "public"
if str(ADMIN_ROOT) not in sys.path:
    sys.path.insert(0, str(ADMIN_ROOT))

import psycopg
from psycopg.rows import dict_row

from app.images.storage import SupabaseStorageBackend


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Sube imágenes WebP locales a Supabase Storage y actualiza producto_imagenes.url."
    )
    parser.add_argument("--db-url", default=os.environ.get("DATABASE_APP_ADMIN_URL", ""), help="URL PostgreSQL (admin_app o postgres)")
    parser.add_argument("--supabase-url", default=os.environ.get("SUPABASE_URL", ""), help="https://<ref>.supabase.co")
    parser.add_argument("--supabase-key", default=os.environ.get("SUPABASE_SERVICE_ROLE_KEY", ""), help="Secret Key o Service Role Key")
    parser.add_argument("--bucket", default="products", help="Nombre del bucket público en Supabase Storage")
    parser.add_argument("--dry-run", action="store_true", help="Simula sin subir ni modificar la base de datos")
    args = parser.parse_args()

    if not args.db_url or not args.supabase_url or not args.supabase_key:
        print(
            "ERROR: Faltan parámetros (--db-url, --supabase-url, --supabase-key o sus variables de entorno).",
            file=sys.stderr,
        )
        sys.exit(1)

    storage = SupabaseStorageBackend(args.supabase_url, args.supabase_key, bucket=args.bucket)
    bucket_info = storage.test_bucket()
    if not bucket_info.get("public"):
        print(
            f"ADVERTENCIA: El bucket '{args.bucket}' no figura como público en Supabase Storage.",
            file=sys.stderr,
        )

    connect_kwargs: dict[str, object] = {
        "row_factory": dict_row,
        "connect_timeout": 10,
        "prepare_threshold": None,
    }
    if "sslmode=" not in args.db_url.lower():
        connect_kwargs["sslmode"] = "require"

    migrated = 0
    already_remote = 0
    missing_files: list[str] = []

    with psycopg.connect(args.db_url, **connect_kwargs) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT pi.id, pi.url, p.codigo
                FROM public.producto_imagenes pi
                JOIN public.productos p ON p.id = pi.producto_id
                ORDER BY p.codigo, pi.orden
                """
            )
            rows = list(cur.fetchall())

        print(f"Total de imágenes en producto_imagenes: {len(rows)}")

        for row in rows:
            url = str(row["url"] or "").strip()
            codigo = str(row["codigo"])
            if url.startswith(("http://", "https://")):
                already_remote += 1
                continue
            if not url.startswith("/images/"):
                missing_files.append(f"{codigo}: URL no reconocida ({url})")
                continue

            local_file = (PUBLIC_ROOT / url.lstrip("/")).resolve()
            if not local_file.exists() or not local_file.is_file():
                missing_files.append(f"{codigo}: archivo no encontrado ({local_file})")
                continue

            filename = local_file.name
            target_url = storage.public_url_for(f"{codigo}/{filename}")
            if args.dry_run:
                print(f"[DRY-RUN] {codigo}: {url} -> {target_url} ({round(local_file.stat().st_size / 1024, 1)} KB)")
                migrated += 1
                continue

            uploaded_url = storage.save_product_webp(codigo, filename, local_file.read_bytes())
            with conn.transaction():
                with conn.cursor() as cur:
                    cur.execute(
                        "UPDATE public.producto_imagenes SET url = %s WHERE id = %s",
                        (uploaded_url, row["id"]),
                    )
            print(f"[OK] {codigo}: {uploaded_url}")
            migrated += 1

    print(
        f"\nResumen ({'DRY-RUN' if args.dry_run else 'APLICADO'}): "
        f"migradas={migrated}, ya_remotas={already_remote}, faltantes={len(missing_files)}"
    )
    if missing_files:
        for msg in missing_files:
            print(f"  - {msg}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
