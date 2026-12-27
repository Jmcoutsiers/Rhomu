"""
Capa de acceso a PostgreSQL usando psycopg v3 (rol admin_app).
Centraliza transacciones explícitas, consultas SQL limpias y traducción amigable
de errores de integridad/triggers al español para el usuario final.
"""

from __future__ import annotations

from contextlib import contextmanager
from decimal import Decimal
from typing import Any, Iterator
from urllib.parse import urlparse

import psycopg
from psycopg.rows import dict_row

VALID_UNIDADES: tuple[str, ...] = ("g", "m", "un", "h")
VALID_ROLES: tuple[str, ...] = (
    "cuerpo",
    "base",
    "floron",
    "tapa",
    "agarre",
    "copa",
    "embalaje",
    "desgaste",
    "electrico",
    "herraje",
    "foco",
    "mecanismo",
)


class FriendlyDatabaseError(Exception):
    """Error de base de datos con mensaje entendible en español."""


def translate_pg_error(exc: Exception) -> str:
    if isinstance(exc, FriendlyDatabaseError):
        return str(exc)

    if isinstance(exc, psycopg.errors.UniqueViolation):
        constraint = getattr(exc.diag, "constraint_name", "") or ""
        mapping = {
            "categorias_slug_key": "Ya existe una categoría con ese slug.",
            "uq_categorias_nombre_norm": "Ya existe una categoría con un nombre igual (ignorando tildes y mayúsculas).",
            "uq_subcategorias_cat_nombre_norm": "Ya existe una subcategoría con ese nombre en esta categoría.",
            "insumos_codigo_key": "Ya existe un insumo con ese código.",
            "uq_insumos_nombre_norm": "Ya existe un insumo con un nombre igual (ignorando tildes y mayúsculas).",
            "productos_codigo_key": "Ya existe un producto con ese código.",
            "productos_slug_key": "Ya existe un producto con ese slug.",
            "uq_productos_nombre_norm_activos": "Ya existe un producto activo con un nombre igual (ignorando tildes y mayúsculas).",
            "producto_componentes_pkey": "Ese insumo con ese rol ya está cargado en la receta del producto.",
            "uq_producto_imagenes_portada": "El producto ya tiene una imagen marcada como portada.",
        }
        if constraint in mapping:
            return mapping[constraint]
        return f"Registro duplicado: {getattr(exc.diag, 'message_detail', None) or str(exc)}"

    if isinstance(exc, psycopg.errors.ForeignKeyViolation):
        constraint = getattr(exc.diag, "constraint_name", "") or ""
        if "fk_productos_subcategoria_categoria" in constraint:
            return "La subcategoría elegida no pertenece a la categoría seleccionada."
        if "producto_componentes_insumo_id_fkey" in constraint:
            return "No se puede eliminar este insumo porque está siendo usado en la receta de uno o más productos."
        if "productos_categoria_id_fkey" in constraint or "subcategorias_categoria_id_fkey" in constraint:
            return "No se puede eliminar porque tiene registros asociados (productos o subcategorías)."
        return f"Error de referencia entre tablas: {getattr(exc.diag, 'message_detail', None) or str(exc)}"

    if isinstance(exc, psycopg.errors.CheckViolation):
        primary = getattr(exc.diag, "message_primary", None)
        if primary:
            # Los RAISE EXCEPTION de nuestros triggers ya vienen redactados en español
            if "inmutable" in primary or "publicar" in primary or "portada" in primary or "archivado" in primary:
                return primary
        constraint = getattr(exc.diag, "constraint_name", "") or ""
        if "codigo" in constraint:
            return "El código debe estar en camelCase ASCII sin espacios, tildes ni ñ (ej: lampara016)."
        if "slug" in constraint:
            return "El slug debe usar solo minúsculas, números y guiones (ej: lampara-016)."
        if "merma_cantidad" in constraint:
            return "La merma debe ser mayor o igual a 0 y menor que la cantidad de compra."
        if "color_hex" in constraint:
            return "El color HEX debe tener formato #RRGGBB (ej: #F5F0E6)."
        if "chk_productos_publicado_valido" in constraint:
            return "No se puede publicar el producto: debe estar activo (no archivado) y tener precio de venta mayor a 0."
        return primary or f"Dato fuera de rango o formato inválido: {exc}"

    if isinstance(exc, psycopg.errors.InsufficientPrivilege):
        return "Permiso denegado por PostgreSQL. Verificá que la conexión use el rol 'admin_app'."

    if isinstance(exc, psycopg.OperationalError):
        return (
            "No se pudo conectar con PostgreSQL. Verificá que el servidor esté encendido "
            "y revisá la URL de conexión en 'Configuración'."
        )

    return str(exc)


class DatabaseClient:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn

    @contextmanager
    def connect(self) -> Iterator[psycopg.Connection[dict[str, Any]]]:
        if not self.dsn:
            raise FriendlyDatabaseError("No hay URL de base de datos configurada. Abrí 'Configuración' para cargarla.")
        connect_kwargs: dict[str, Any] = {
            "row_factory": dict_row,
            "connect_timeout": 10,
            # Compatible con Supabase Supavisor (Transaction Mode 6543 y Session Mode 5432)
            "prepare_threshold": None,
        }
        try:
            parsed = urlparse(self.dsn)
            is_local = (parsed.hostname or "") in {"127.0.0.1", "localhost", "::1", ""}
            if not is_local and "sslmode=" not in self.dsn.lower():
                connect_kwargs["sslmode"] = "require"
        except Exception:
            pass
        try:
            conn = psycopg.connect(self.dsn, **connect_kwargs)
        except Exception as exc:
            raise FriendlyDatabaseError(translate_pg_error(exc)) from exc
        try:
            yield conn
        finally:
            conn.close()

    def test_connection(self) -> dict[str, Any]:
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT current_database() AS db, current_user AS usuario, version() AS version"
                )
                return dict(cur.fetchone() or {})

    # ------------------------------------------------------------------
    # Categorías y Subcategorías
    # ------------------------------------------------------------------
    def list_categorias(self, only_active: bool = False) -> list[dict[str, Any]]:
        sql = """
            SELECT c.id, c.nombre, c.slug, c.imagen_url, c.activo,
                   COUNT(DISTINCT p.id) FILTER (WHERE p.archivado_en IS NULL) AS productos_count
            FROM public.categorias c
            LEFT JOIN public.productos p ON p.categoria_id = c.id
        """
        if only_active:
            sql += " WHERE c.activo = TRUE"
        sql += " GROUP BY c.id ORDER BY c.nombre"
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql)
                return list(cur.fetchall())

    def save_categoria(
        self,
        *,
        categoria_id: Any | None,
        nombre: str,
        slug: str,
        imagen_url: str | None,
        activo: bool,
    ) -> dict[str, Any]:
        try:
            with self.connect() as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        if categoria_id is None:
                            cur.execute(
                                """
                                INSERT INTO public.categorias (nombre, slug, imagen_url, activo)
                                VALUES (%s, %s, %s, %s)
                                RETURNING *
                                """,
                                (nombre.strip(), slug.strip(), (imagen_url or "").strip() or None, activo),
                            )
                        else:
                            cur.execute(
                                """
                                UPDATE public.categorias
                                SET nombre = %s, slug = %s, imagen_url = %s, activo = %s
                                WHERE id = %s
                                RETURNING *
                                """,
                                (nombre.strip(), slug.strip(), (imagen_url or "").strip() or None, activo, categoria_id),
                            )
                        return dict(cur.fetchone() or {})
        except Exception as exc:
            raise FriendlyDatabaseError(translate_pg_error(exc)) from exc

    def delete_categoria(self, categoria_id: Any) -> None:
        try:
            with self.connect() as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute("DELETE FROM public.categorias WHERE id = %s", (categoria_id,))
        except Exception as exc:
            raise FriendlyDatabaseError(translate_pg_error(exc)) from exc

    def list_subcategorias(self, categoria_id: Any | None = None) -> list[dict[str, Any]]:
        sql = """
            SELECT s.id, s.categoria_id, c.nombre AS categoria_nombre, s.nombre, s.activo
            FROM public.subcategorias s
            JOIN public.categorias c ON c.id = s.categoria_id
        """
        params: tuple[Any, ...] = ()
        if categoria_id is not None:
            sql += " WHERE s.categoria_id = %s"
            params = (categoria_id,)
        sql += " ORDER BY c.nombre, s.nombre"
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return list(cur.fetchall())

    def save_subcategoria(
        self,
        *,
        subcategoria_id: Any | None,
        categoria_id: Any,
        nombre: str,
        activo: bool,
    ) -> dict[str, Any]:
        try:
            with self.connect() as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        if subcategoria_id is None:
                            cur.execute(
                                """
                                INSERT INTO public.subcategorias (categoria_id, nombre, activo)
                                VALUES (%s, %s, %s)
                                RETURNING *
                                """,
                                (categoria_id, nombre.strip(), activo),
                            )
                        else:
                            cur.execute(
                                """
                                UPDATE public.subcategorias
                                SET categoria_id = %s, nombre = %s, activo = %s
                                WHERE id = %s
                                RETURNING *
                                """,
                                (categoria_id, nombre.strip(), activo, subcategoria_id),
                            )
                        return dict(cur.fetchone() or {})
        except Exception as exc:
            raise FriendlyDatabaseError(translate_pg_error(exc)) from exc

    def delete_subcategoria(self, subcategoria_id: Any) -> None:
        try:
            with self.connect() as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute("DELETE FROM public.subcategorias WHERE id = %s", (subcategoria_id,))
        except Exception as exc:
            raise FriendlyDatabaseError(translate_pg_error(exc)) from exc

    # ------------------------------------------------------------------
    # Insumos
    # ------------------------------------------------------------------
    def list_insumos(self, only_active: bool = False) -> list[dict[str, Any]]:
        sql = """
            SELECT id, codigo, nombre, proveedor,
                   precio_compra, cantidad_compra, merma_cantidad,
                   unidad, activo, updated_at,
                   ROUND(precio_compra / (cantidad_compra - merma_cantidad), 4) AS costo_unitario_neto
            FROM public.insumos
        """
        if only_active:
            sql += " WHERE activo = TRUE"
        sql += " ORDER BY codigo"
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql)
                return list(cur.fetchall())

    def save_insumo(
        self,
        *,
        insumo_id: Any | None,
        codigo: str,
        nombre: str,
        proveedor: str | None,
        precio_compra: Decimal,
        cantidad_compra: Decimal,
        merma_cantidad: Decimal,
        unidad: str,
        activo: bool,
    ) -> dict[str, Any]:
        try:
            with self.connect() as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        if insumo_id is None:
                            cur.execute(
                                """
                                INSERT INTO public.insumos
                                  (codigo, nombre, proveedor, precio_compra, cantidad_compra, merma_cantidad, unidad, activo)
                                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                                RETURNING *
                                """,
                                (
                                    codigo.strip(),
                                    nombre.strip(),
                                    (proveedor or "").strip() or None,
                                    precio_compra,
                                    cantidad_compra,
                                    merma_cantidad,
                                    unidad,
                                    activo,
                                ),
                            )
                        else:
                            cur.execute(
                                """
                                UPDATE public.insumos
                                SET codigo = %s,
                                    nombre = %s,
                                    proveedor = %s,
                                    precio_compra = %s,
                                    cantidad_compra = %s,
                                    merma_cantidad = %s,
                                    unidad = %s,
                                    activo = %s
                                WHERE id = %s
                                RETURNING *
                                """,
                                (
                                    codigo.strip(),
                                    nombre.strip(),
                                    (proveedor or "").strip() or None,
                                    precio_compra,
                                    cantidad_compra,
                                    merma_cantidad,
                                    unidad,
                                    activo,
                                    insumo_id,
                                ),
                            )
                        return dict(cur.fetchone() or {})
        except Exception as exc:
            raise FriendlyDatabaseError(translate_pg_error(exc)) from exc

    def delete_insumo(self, insumo_id: Any) -> None:
        try:
            with self.connect() as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute("DELETE FROM public.insumos WHERE id = %s", (insumo_id,))
        except Exception as exc:
            raise FriendlyDatabaseError(translate_pg_error(exc)) from exc

    # ------------------------------------------------------------------
    # Productos, Componentes (Receta) y Variantes
    # ------------------------------------------------------------------
    def list_productos(
        self,
        *,
        search: str = "",
        categoria_id: Any | None = None,
        publicado_filter: str = "todos",  # "todos" | "publicados" | "borradores"
        include_archived: bool = False,
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []

        if not include_archived:
            clauses.append("p.archivado_en IS NULL")
        if categoria_id is not None:
            clauses.append("p.categoria_id = %s")
            params.append(categoria_id)
        if publicado_filter == "publicados":
            clauses.append("p.publicado = TRUE")
        elif publicado_filter == "borradores":
            clauses.append("p.publicado = FALSE")
        elif publicado_filter == "estrenos":
            clauses.append("p.es_estreno = TRUE")
        elif publicado_filter == "populares":
            clauses.append("p.es_popular = TRUE")
        if search.strip():
            clauses.append("(p.codigo ILIKE %s OR p.nombre ILIKE %s OR p.slug ILIKE %s)")
            like = f"%{search.strip()}%"
            params.extend([like, like, like])

        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        sql = f"""
            SELECT
              p.*,
              c.nombre AS categoria_nombre,
              c.slug AS categoria_slug,
              s.nombre AS subcategoria_nombre,
              EXISTS (
                SELECT 1 FROM public.producto_imagenes pi
                WHERE pi.producto_id = p.id AND pi.es_portada = TRUE
              ) AS tiene_portada,
              (SELECT COUNT(*) FROM public.producto_imagenes pi WHERE pi.producto_id = p.id) AS imagenes_count,
              (SELECT COUNT(*) FROM public.producto_componentes pc WHERE pc.producto_id = p.id) AS componentes_count
            FROM public.productos p
            JOIN public.categorias c ON c.id = p.categoria_id
            LEFT JOIN public.subcategorias s ON s.id = p.subcategoria_id
            {where}
            ORDER BY p.archivado_en NULLS FIRST, c.nombre, p.codigo
        """
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, tuple(params))
                return list(cur.fetchall())

    def get_producto(self, producto_id: Any) -> dict[str, Any] | None:
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT p.*,
                           EXISTS (
                             SELECT 1 FROM public.producto_imagenes pi
                             WHERE pi.producto_id = p.id AND pi.es_portada = TRUE
                           ) AS tiene_portada
                    FROM public.productos p
                    WHERE p.id = %s
                    """,
                    (producto_id,),
                )
                row = cur.fetchone()
                return dict(row) if row else None

    def save_producto(
        self,
        *,
        producto_id: Any | None,
        codigo: str,
        nombre: str,
        slug: str,
        descripcion: str,
        categoria_id: Any,
        subcategoria_id: Any | None,
        publicado: bool,
        margen_override: Decimal | None,
        precio_manual: Decimal | None,
        es_estreno: bool = False,
        es_popular: bool = False,
    ) -> dict[str, Any]:
        try:
            with self.connect() as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        if producto_id is None:
                            cur.execute(
                                """
                                INSERT INTO public.productos (
                                  codigo, nombre, slug, descripcion,
                                  categoria_id, subcategoria_id,
                                  publicado, margen_override, precio_manual,
                                  es_estreno, es_popular
                                )
                                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                                RETURNING *
                                """,
                                (
                                    codigo.strip(),
                                    nombre.strip(),
                                    slug.strip(),
                                    descripcion.strip(),
                                    categoria_id,
                                    subcategoria_id,
                                    publicado,
                                    margen_override,
                                    precio_manual,
                                    es_estreno,
                                    es_popular,
                                ),
                            )
                        else:
                            # Nota: codigo es inmutable; no se sobrescribe en UPDATE
                            cur.execute(
                                """
                                UPDATE public.productos
                                SET nombre = %s,
                                    slug = %s,
                                    descripcion = %s,
                                    categoria_id = %s,
                                    subcategoria_id = %s,
                                    publicado = %s,
                                    margen_override = %s,
                                    precio_manual = %s,
                                    es_estreno = %s,
                                    es_popular = %s
                                WHERE id = %s
                                RETURNING *
                                """,
                                (
                                    nombre.strip(),
                                    slug.strip(),
                                    descripcion.strip(),
                                    categoria_id,
                                    subcategoria_id,
                                    publicado,
                                    margen_override,
                                    precio_manual,
                                    es_estreno,
                                    es_popular,
                                    producto_id,
                                ),
                            )
                        return dict(cur.fetchone() or {})
        except Exception as exc:
            raise FriendlyDatabaseError(translate_pg_error(exc)) from exc

    def set_producto_publicado(self, producto_id: Any, publicado: bool) -> dict[str, Any]:
        try:
            with self.connect() as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            "UPDATE public.productos SET publicado = %s WHERE id = %s RETURNING *",
                            (publicado, producto_id),
                        )
                        return dict(cur.fetchone() or {})
        except Exception as exc:
            raise FriendlyDatabaseError(translate_pg_error(exc)) from exc

    def archive_producto(self, producto_id: Any, archived: bool) -> dict[str, Any]:
        try:
            with self.connect() as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        if archived:
                            cur.execute(
                                """
                                UPDATE public.productos
                                SET publicado = FALSE, archivado_en = NOW()
                                WHERE id = %s
                                RETURNING *
                                """,
                                (producto_id,),
                            )
                        else:
                            cur.execute(
                                """
                                UPDATE public.productos
                                SET archivado_en = NULL
                                WHERE id = %s
                                RETURNING *
                                """,
                                (producto_id,),
                            )
                        return dict(cur.fetchone() or {})
        except Exception as exc:
            raise FriendlyDatabaseError(translate_pg_error(exc)) from exc

    def list_componentes(self, producto_id: Any) -> list[dict[str, Any]]:
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                      pc.producto_id, pc.insumo_id, pc.rol, pc.cantidad,
                      i.codigo AS insumo_codigo, i.nombre AS insumo_nombre, i.unidad,
                      ROUND(i.precio_compra / (i.cantidad_compra - i.merma_cantidad), 4) AS costo_unitario,
                      ROUND(pc.cantidad * (i.precio_compra / (i.cantidad_compra - i.merma_cantidad)), 2) AS subtotal
                    FROM public.producto_componentes pc
                    JOIN public.insumos i ON i.id = pc.insumo_id
                    WHERE pc.producto_id = %s
                    ORDER BY pc.rol, i.codigo
                    """,
                    (producto_id,),
                )
                return list(cur.fetchall())

    def upsert_componente(self, producto_id: Any, insumo_id: Any, rol: str, cantidad: Decimal) -> None:
        try:
            with self.connect() as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            INSERT INTO public.producto_componentes (producto_id, insumo_id, rol, cantidad)
                            VALUES (%s, %s, %s, %s)
                            ON CONFLICT (producto_id, insumo_id, rol)
                            DO UPDATE SET cantidad = EXCLUDED.cantidad
                            """,
                            (producto_id, insumo_id, rol, cantidad),
                        )
        except Exception as exc:
            raise FriendlyDatabaseError(translate_pg_error(exc)) from exc

    def delete_componente(self, producto_id: Any, insumo_id: Any, rol: str) -> None:
        try:
            with self.connect() as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            DELETE FROM public.producto_componentes
                            WHERE producto_id = %s AND insumo_id = %s AND rol = %s
                            """,
                            (producto_id, insumo_id, rol),
                        )
        except Exception as exc:
            raise FriendlyDatabaseError(translate_pg_error(exc)) from exc

    def list_variantes(self, producto_id: Any) -> list[dict[str, Any]]:
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, producto_id, nombre, color_hex, precio_delta
                    FROM public.producto_variantes
                    WHERE producto_id = %s
                    ORDER BY nombre
                    """,
                    (producto_id,),
                )
                return list(cur.fetchall())

    def save_variante(
        self,
        *,
        variante_id: Any | None,
        producto_id: Any,
        nombre: str,
        color_hex: str,
        precio_delta: Decimal,
    ) -> dict[str, Any]:
        try:
            with self.connect() as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        if variante_id is None:
                            cur.execute(
                                """
                                INSERT INTO public.producto_variantes (producto_id, nombre, color_hex, precio_delta)
                                VALUES (%s, %s, %s, %s)
                                RETURNING *
                                """,
                                (producto_id, nombre.strip(), color_hex.strip().upper(), precio_delta),
                            )
                        else:
                            cur.execute(
                                """
                                UPDATE public.producto_variantes
                                SET nombre = %s, color_hex = %s, precio_delta = %s
                                WHERE id = %s
                                RETURNING *
                                """,
                                (nombre.strip(), color_hex.strip().upper(), precio_delta, variante_id),
                            )
                        return dict(cur.fetchone() or {})
        except Exception as exc:
            raise FriendlyDatabaseError(translate_pg_error(exc)) from exc

    def delete_variante(self, variante_id: Any) -> None:
        try:
            with self.connect() as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute("DELETE FROM public.producto_variantes WHERE id = %s", (variante_id,))
        except Exception as exc:
            raise FriendlyDatabaseError(translate_pg_error(exc)) from exc

    # ------------------------------------------------------------------
    # Motor SQL exclusivo de precios e historial
    # ------------------------------------------------------------------
    def get_parametros_precio(self) -> dict[str, Any]:
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM public.parametros_precio WHERE id = 1")
                return dict(cur.fetchone() or {})

    def preview_precios(
        self,
        *,
        margen_pct: Decimal | None = None,
        redondeo_multiplo: int | None = None,
        costo_indirecto: Decimal | None = None,
        producto_ids: list[Any] | None = None,
    ) -> list[dict[str, Any]]:
        try:
            with self.connect() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT * FROM public.fn_preview_precios(%s, %s, %s, %s::uuid[])",
                        (margen_pct, redondeo_multiplo, costo_indirecto, producto_ids),
                    )
                    return list(cur.fetchall())
        except Exception as exc:
            raise FriendlyDatabaseError(translate_pg_error(exc)) from exc

    def aplicar_precios(
        self,
        *,
        margen_pct: Decimal | None = None,
        redondeo_multiplo: int | None = None,
        costo_indirecto: Decimal | None = None,
        producto_ids: list[Any] | None = None,
        actualizar_parametros: bool = True,
    ) -> dict[str, Any]:
        try:
            with self.connect() as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            "SELECT * FROM public.fn_aplicar_precios(%s, %s, %s, %s::uuid[], %s)",
                            (
                                margen_pct,
                                redondeo_multiplo,
                                costo_indirecto,
                                producto_ids,
                                actualizar_parametros,
                            ),
                        )
                        return dict(cur.fetchone() or {})
        except Exception as exc:
            raise FriendlyDatabaseError(translate_pg_error(exc)) from exc

    def list_historial_precios(self, limit: int = 200) -> list[dict[str, Any]]:
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT h.id, h.fecha, p.codigo, p.nombre AS producto_nombre,
                           h.costo_redondeado, h.precio_anterior, h.precio_nuevo,
                           h.margen_usado, h.costo_indirecto_usado
                    FROM public.historial_precios h
                    JOIN public.productos p ON p.id = h.producto_id
                    ORDER BY h.fecha DESC
                    LIMIT %s
                    """,
                    (limit,),
                )
                return list(cur.fetchall())

    # ------------------------------------------------------------------
    # Imágenes (FASE 5)
    # ------------------------------------------------------------------
    def list_imagenes(self, producto_id: Any) -> list[dict[str, Any]]:
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, producto_id, url, orden, es_portada, hash
                    FROM public.producto_imagenes
                    WHERE producto_id = %s
                    ORDER BY orden, id
                    """,
                    (producto_id,),
                )
                return list(cur.fetchall())

    def add_or_update_imagen(
        self,
        *,
        producto_id: Any,
        url: str,
        orden: int,
        es_portada: bool,
        file_hash: str | None,
    ) -> dict[str, Any]:
        """Inserta una imagen o actualiza su URL/orden si ya existe el mismo hash para el producto."""
        try:
            with self.connect() as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        if file_hash:
                            cur.execute(
                                """
                                SELECT id FROM public.producto_imagenes
                                WHERE producto_id = %s AND hash = %s
                                """,
                                (producto_id, file_hash),
                            )
                            existing = cur.fetchone()
                            if existing:
                                if es_portada:
                                    cur.execute(
                                        "UPDATE public.producto_imagenes SET es_portada = FALSE WHERE producto_id = %s AND id <> %s",
                                        (producto_id, existing["id"]),
                                    )
                                cur.execute(
                                    """
                                    UPDATE public.producto_imagenes
                                    SET url = %s, orden = %s, es_portada = %s
                                    WHERE id = %s
                                    RETURNING *
                                    """,
                                    (url, orden, es_portada, existing["id"]),
                                )
                                return dict(cur.fetchone() or {})

                        if es_portada:
                            cur.execute(
                                "UPDATE public.producto_imagenes SET es_portada = FALSE WHERE producto_id = %s",
                                (producto_id,),
                            )
                        cur.execute(
                            """
                            INSERT INTO public.producto_imagenes (producto_id, url, orden, es_portada, hash)
                            VALUES (%s, %s, %s, %s, %s)
                            RETURNING *
                            """,
                            (producto_id, url, orden, es_portada, file_hash),
                        )
                        return dict(cur.fetchone() or {})
        except Exception as exc:
            raise FriendlyDatabaseError(translate_pg_error(exc)) from exc

    def set_imagen_portada(self, producto_id: Any, imagen_id: Any) -> None:
        """Cambia la portada en una sola transacción (compatible con trigger diferido 008)."""
        try:
            with self.connect() as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            "UPDATE public.producto_imagenes SET es_portada = FALSE WHERE producto_id = %s AND es_portada = TRUE",
                            (producto_id,),
                        )
                        cur.execute(
                            "UPDATE public.producto_imagenes SET es_portada = TRUE WHERE id = %s AND producto_id = %s",
                            (imagen_id, producto_id),
                        )
        except Exception as exc:
            raise FriendlyDatabaseError(translate_pg_error(exc)) from exc

    def reorder_imagenes(self, producto_id: Any, ordered_ids: list[Any]) -> None:
        try:
            with self.connect() as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        for idx, img_id in enumerate(ordered_ids, start=1):
                            cur.execute(
                                "UPDATE public.producto_imagenes SET orden = %s WHERE id = %s AND producto_id = %s",
                                (idx, img_id, producto_id),
                            )
        except Exception as exc:
            raise FriendlyDatabaseError(translate_pg_error(exc)) from exc

    def delete_imagen(self, imagen_id: Any) -> None:
        try:
            with self.connect() as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute("DELETE FROM public.producto_imagenes WHERE id = %s", (imagen_id,))
        except Exception as exc:
            raise FriendlyDatabaseError(translate_pg_error(exc)) from exc
