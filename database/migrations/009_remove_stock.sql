-- ============================================================================
-- Migración 009: Eliminación definitiva de stock (producción 100% a demanda)
-- Idempotente.
-- - Recrea vw_productos_publicos y vw_producto_variantes_publicas sin stock
--   manteniendo security_invoker = true y security_barrier = true.
-- - Elimina la columna stock de public.productos y public.producto_variantes.
-- - Re-otorga permisos mínimos de SELECT a web_app y admin_app.
-- ============================================================================

DROP VIEW IF EXISTS public.vw_productos_publicos;
DROP VIEW IF EXISTS public.vw_producto_variantes_publicas;

ALTER TABLE public.productos DROP COLUMN IF EXISTS stock;
ALTER TABLE public.producto_variantes DROP COLUMN IF EXISTS stock;

CREATE OR REPLACE VIEW public.vw_productos_publicos
WITH (security_invoker = true, security_barrier = true) AS
SELECT
  p.id,
  p.codigo,
  p.nombre,
  p.slug,
  p.descripcion,
  p.categoria_id,
  c.nombre AS categoria_nombre,
  c.slug AS categoria_slug,
  p.subcategoria_id,
  s.nombre AS subcategoria_nombre,
  p.precio_venta,
  p.updated_at
FROM public.productos p
INNER JOIN public.categorias c ON c.id = p.categoria_id
LEFT JOIN public.subcategorias s
  ON s.id = p.subcategoria_id
  AND s.activo = TRUE
WHERE p.publicado = TRUE
  AND p.archivado_en IS NULL
  AND c.activo = TRUE;

CREATE OR REPLACE VIEW public.vw_producto_variantes_publicas
WITH (security_invoker = true, security_barrier = true) AS
SELECT
  v.id,
  v.producto_id,
  v.nombre,
  v.color_hex,
  v.precio_delta
FROM public.producto_variantes v
INNER JOIN public.productos p ON p.id = v.producto_id
INNER JOIN public.categorias c ON c.id = p.categoria_id
WHERE p.publicado = TRUE
  AND p.archivado_en IS NULL
  AND c.activo = TRUE;

REVOKE ALL ON
  public.vw_productos_publicos,
  public.vw_producto_variantes_publicas
FROM PUBLIC;

DO $$
DECLARE
  v_rol TEXT;
BEGIN
  FOREACH v_rol IN ARRAY ARRAY['anon', 'authenticated'] LOOP
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = v_rol) THEN
      EXECUTE format('REVOKE ALL ON public.vw_productos_publicos, public.vw_producto_variantes_publicas FROM %I', v_rol);
    END IF;
  END LOOP;
END
$$;

GRANT SELECT ON
  public.vw_productos_publicos,
  public.vw_producto_variantes_publicas
TO web_app, admin_app;

REVOKE ALL ON public.productos, public.producto_variantes FROM web_app;

GRANT SELECT (
  id, codigo, nombre, slug, descripcion,
  categoria_id, subcategoria_id,
  precio_venta, publicado, archivado_en, updated_at
) ON public.productos TO web_app;

GRANT SELECT (id, producto_id, nombre, color_hex, precio_delta)
  ON public.producto_variantes TO web_app;
