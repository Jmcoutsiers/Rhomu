"""
Gestión de respaldos completos (JSON + CSV) con retención automática de los últimos 30 respaldos
y restauración transaccional completa hacia PostgreSQL (compatible con rol admin_app y triggers).
"""

from __future__ import annotations

import csv
import json
import shutil
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from app.db import DatabaseClient, FriendlyDatabaseError, translate_pg_error

BACKUP_TABLES_ORDER: tuple[str, ...] = (
    "categorias",
    "subcategorias",
    "parametros_precio",
    "insumos",
    "productos",
    "producto_componentes",
    "producto_imagenes",
    "producto_variantes",
    "historial_precios",
)

MAX_BACKUPS_RETENTION = 30


@dataclass
class BackupInfo:
    folder: Path
    json_path: Path
    csv_dir: Path
    created_at: str
    tag: str
    counts: dict[str, int]


def _json_default(obj: Any) -> Any:
    if isinstance(obj, Decimal):
        return str(obj)
    if isinstance(obj, datetime):
        return obj.isoformat()
    return str(obj)


def _prune_old_backups(backup_root: Path, max_keep: int = MAX_BACKUPS_RETENTION) -> int:
    if not backup_root.exists():
        return 0
    dirs = sorted(
        [p for p in backup_root.iterdir() if p.is_dir() and p.name.startswith("respaldo_")],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    removed = 0
    for old_dir in dirs[max_keep:]:
        try:
            shutil.rmtree(old_dir)
            removed += 1
        except OSError:
            pass
    return removed


def create_full_backup(
    db: DatabaseClient,
    backup_root: Path,
    tag: str = "manual",
    max_keep: int = MAX_BACKUPS_RETENTION,
) -> BackupInfo:
    backup_root.mkdir(parents=True, exist_ok=True)
    safe_tag = "".join(ch if ch.isalnum() or ch in {"-", "_"} else "_" for ch in tag).strip("_") or "manual"
    now = datetime.now()
    folder_name = f"respaldo_{now.strftime('%Y%m%d_%H%M%S_%f')[:19]}_{safe_tag}"
    backup_folder = backup_root / folder_name
    csv_dir = backup_folder / "csv"
    csv_dir.mkdir(parents=True, exist_ok=True)

    snapshot: dict[str, Any] = {
        "schema_version": "rhomu_v1",
        "created_at": now.isoformat(),
        "tag": safe_tag,
        "tables": {},
    }
    counts: dict[str, int] = {}

    with db.connect() as conn:
        with conn.cursor() as cur:
            for table in BACKUP_TABLES_ORDER:
                cur.execute(f"SELECT * FROM public.{table}")
                rows = [dict(r) for r in cur.fetchall()]
                snapshot["tables"][table] = rows
                counts[table] = len(rows)

                # Exportar CSV por tabla
                csv_path = csv_dir / f"{table}.csv"
                if rows:
                    fieldnames = list(rows[0].keys())
                    with csv_path.open("w", encoding="utf-8-sig", newline="") as fh:
                        writer = csv.DictWriter(fh, fieldnames=fieldnames)
                        writer.writeheader()
                        for row in rows:
                            writer.writerow(
                                {k: ("" if v is None else _json_default(v)) for k, v in row.items()}
                            )
                else:
                    csv_path.write_text("", encoding="utf-8-sig")

    json_path = backup_folder / "respaldo.json"
    json_path.write_text(
        json.dumps(snapshot, ensure_ascii=False, indent=2, default=_json_default),
        encoding="utf-8",
    )

    _prune_old_backups(backup_root, max_keep=max_keep)

    return BackupInfo(
        folder=backup_folder,
        json_path=json_path,
        csv_dir=csv_dir,
        created_at=snapshot["created_at"],
        tag=safe_tag,
        counts=counts,
    )


def list_backups(backup_root: Path) -> list[BackupInfo]:
    if not backup_root.exists():
        return []
    result: list[BackupInfo] = []
    dirs = sorted(
        [p for p in backup_root.iterdir() if p.is_dir() and p.name.startswith("respaldo_")],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for folder in dirs:
        json_path = folder / "respaldo.json"
        if not json_path.exists():
            continue
        try:
            meta = json.loads(json_path.read_text(encoding="utf-8"))
            tables = meta.get("tables", {})
            counts = {t: len(tables.get(t, [])) for t in BACKUP_TABLES_ORDER}
            result.append(
                BackupInfo(
                    folder=folder,
                    json_path=json_path,
                    csv_dir=folder / "csv",
                    created_at=meta.get("created_at", ""),
                    tag=meta.get("tag", "manual"),
                    counts=counts,
                )
            )
        except (OSError, json.JSONDecodeError):
            continue
    return result


def restore_from_json_backup(db: DatabaseClient, json_path: Path) -> dict[str, int]:
    """
    Restaura un respaldo JSON completo dentro de una sola transacción.
    Nota: historial_precios es append-only para admin_app (sin DELETE), por lo que
    se reinsertan solo registros faltantes por id (ON CONFLICT DO NOTHING).
    """
    if not json_path.exists():
        raise FileNotFoundError(f"No se encontró el archivo de respaldo: {json_path}")

    data = json.loads(json_path.read_text(encoding="utf-8"))
    tables: dict[str, list[dict[str, Any]]] = data.get("tables", {})
    if "categorias" not in tables or "productos" not in tables:
        raise FriendlyDatabaseError("El archivo JSON no tiene el formato válido de respaldo Rhomu.")

    restored_counts: dict[str, int] = {}

    try:
        with db.connect() as conn:
            with conn.transaction():
                with conn.cursor() as cur:
                    # 1. Limpiar tablas editables en orden inverso de FK
                    cur.execute("DELETE FROM public.producto_variantes")
                    cur.execute("DELETE FROM public.producto_imagenes")
                    cur.execute("DELETE FROM public.producto_componentes")
                    cur.execute("DELETE FROM public.productos")
                    cur.execute("DELETE FROM public.insumos")
                    cur.execute("DELETE FROM public.subcategorias")
                    cur.execute("DELETE FROM public.categorias")

                    # 2. Restaurar categorias
                    for r in tables.get("categorias", []):
                        cur.execute(
                            """
                            INSERT INTO public.categorias (id, nombre, slug, imagen_url, activo)
                            VALUES (%s, %s, %s, %s, %s)
                            """,
                            (r["id"], r["nombre"], r["slug"], r.get("imagen_url"), r.get("activo", True)),
                        )
                    restored_counts["categorias"] = len(tables.get("categorias", []))

                    # 3. Restaurar subcategorias
                    for r in tables.get("subcategorias", []):
                        cur.execute(
                            """
                            INSERT INTO public.subcategorias (id, categoria_id, nombre, activo)
                            VALUES (%s, %s, %s, %s)
                            """,
                            (r["id"], r["categoria_id"], r["nombre"], r.get("activo", True)),
                        )
                    restored_counts["subcategorias"] = len(tables.get("subcategorias", []))

                    # 4. Restaurar parametros_precio
                    params_rows = tables.get("parametros_precio", [])
                    if params_rows:
                        r = params_rows[0]
                        cur.execute(
                            """
                            UPDATE public.parametros_precio
                            SET margen_ganancia_pct = %s,
                                redondeo_multiplo = %s,
                                costo_indirecto = %s
                            WHERE id = 1
                            """,
                            (r["margen_ganancia_pct"], r["redondeo_multiplo"], r["costo_indirecto"]),
                        )
                    restored_counts["parametros_precio"] = len(params_rows)

                    # 5. Restaurar insumos
                    for r in tables.get("insumos", []):
                        cur.execute(
                            """
                            INSERT INTO public.insumos (
                              id, codigo, nombre, proveedor,
                              precio_compra, cantidad_compra, merma_cantidad,
                              unidad, activo
                            )
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                            """,
                            (
                                r["id"],
                                r["codigo"],
                                r["nombre"],
                                r.get("proveedor"),
                                r["precio_compra"],
                                r["cantidad_compra"],
                                r["merma_cantidad"],
                                r["unidad"],
                                r.get("activo", True),
                            ),
                        )
                    restored_counts["insumos"] = len(tables.get("insumos", []))

                    # 6. Restaurar productos (inicialmente publicado=FALSE para luego cargar imágenes y publicar)
                    published_ids: list[Any] = []
                    for r in tables.get("productos", []):
                        if r.get("publicado"):
                            published_ids.append(r["id"])
                        cur.execute(
                            """
                            INSERT INTO public.productos (
                              id, codigo, nombre, slug, descripcion,
                              categoria_id, subcategoria_id,
                              publicado, costo_calculado, costo_redondeado, precio_venta,
                              margen_override, precio_manual, archivado_en
                            )
                            VALUES (%s, %s, %s, %s, %s, %s, %s, FALSE, %s, %s, %s, %s, %s, %s)
                            """,
                            (
                                r["id"],
                                r["codigo"],
                                r["nombre"],
                                r["slug"],
                                r.get("descripcion") or "",
                                r["categoria_id"],
                                r.get("subcategoria_id"),
                                r.get("costo_calculado"),
                                r.get("costo_redondeado"),
                                r.get("precio_venta"),
                                r.get("margen_override"),
                                r.get("precio_manual"),
                                r.get("archivado_en"),
                            ),
                        )
                    restored_counts["productos"] = len(tables.get("productos", []))

                    # 7. Restaurar componentes
                    for r in tables.get("producto_componentes", []):
                        cur.execute(
                            """
                            INSERT INTO public.producto_componentes (producto_id, insumo_id, rol, cantidad)
                            VALUES (%s, %s, %s, %s)
                            """,
                            (r["producto_id"], r["insumo_id"], r["rol"], r["cantidad"]),
                        )
                    restored_counts["producto_componentes"] = len(tables.get("producto_componentes", []))

                    # 8. Restaurar imágenes
                    for r in tables.get("producto_imagenes", []):
                        cur.execute(
                            """
                            INSERT INTO public.producto_imagenes (id, producto_id, url, orden, es_portada, hash)
                            VALUES (%s, %s, %s, %s, %s, %s)
                            """,
                            (
                                r["id"],
                                r["producto_id"],
                                r["url"],
                                r["orden"],
                                r.get("es_portada", False),
                                r.get("hash"),
                            ),
                        )
                    restored_counts["producto_imagenes"] = len(tables.get("producto_imagenes", []))

                    # 9. Restaurar variantes
                    for r in tables.get("producto_variantes", []):
                        cur.execute(
                            """
                            INSERT INTO public.producto_variantes (id, producto_id, nombre, color_hex, precio_delta)
                            VALUES (%s, %s, %s, %s, %s)
                            """,
                            (
                                r["id"],
                                r["producto_id"],
                                r["nombre"],
                                r["color_hex"],
                                r.get("precio_delta", 0),
                            ),
                        )
                    restored_counts["producto_variantes"] = len(tables.get("producto_variantes", []))

                    # 10. Re-activar publicado=TRUE en los productos que tenían portada y precio válidos
                    for pid in published_ids:
                        cur.execute(
                            """
                            UPDATE public.productos p
                            SET publicado = TRUE
                            WHERE p.id = %s
                              AND p.archivado_en IS NULL
                              AND p.precio_venta IS NOT NULL
                              AND p.precio_venta > 0
                              AND EXISTS (
                                SELECT 1 FROM public.producto_imagenes pi
                                WHERE pi.producto_id = p.id AND pi.es_portada = TRUE
                              )
                            """,
                            (pid,),
                        )

                    # 11. Restaurar historial_precios faltante (append-only)
                    for r in tables.get("historial_precios", []):
                        cur.execute(
                            """
                            INSERT INTO public.historial_precios (
                              id, producto_id, costo_redondeado, precio_anterior,
                              precio_nuevo, margen_usado, costo_indirecto_usado, fecha
                            )
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                            ON CONFLICT (id) DO NOTHING
                            """,
                            (
                                r["id"],
                                r["producto_id"],
                                r.get("costo_redondeado"),
                                r.get("precio_anterior"),
                                r["precio_nuevo"],
                                r.get("margen_usado"),
                                r.get("costo_indirecto_usado"),
                                r["fecha"],
                            ),
                        )
                    restored_counts["historial_precios"] = len(tables.get("historial_precios", []))
    except Exception as exc:
        raise FriendlyDatabaseError(translate_pg_error(exc)) from exc

    return restored_counts
