-- ============================================================================
-- Migración 010: Flags es_estreno y es_popular en public.productos
-- Idempotente.
-- - Agrega columnas booleanas es_estreno y es_popular (DEFAULT FALSE) para
--   etiquetar piezas en las colecciones "Estrenos" y "Populares" sin mezclar
--   ni duplicar su categoría estructural (Iluminación / Decoración).
-- - Crea índices parciales para consultas rápidas de catálogo publicado.
-- - Recrea public.vw_productos_publicos con security_invoker = true y
--   security_barrier = true exponiendo es_estreno y es_popular.
-- - Mantiene el aislamiento mínimo de permisos para web_app y admin_app.
-- ============================================================================

ALTER TABLE public.productos
  ADD COLUMN IF NOT EXISTS es_estreno BOOLEAN NOT NULL DEFAULT FALSE,
  ADD COLUMN IF NOT EXISTS es_popular BOOLEAN NOT NULL DEFAULT FALSE;

CREATE INDEX IF NOT EXISTS idx_productos_es_estreno
  ON public.productos (updated_at DESC)
  WHERE es_estreno = TRUE AND publicado = TRUE AND archivado_en IS NULL;

CREATE INDEX IF NOT EXISTS idx_productos_es_popular
  ON public.productos (updated_at DESC)
  WHERE es_popular = TRUE AND publicado = TRUE AND archivado_en IS NULL;

DROP VIEW IF EXISTS public.vw_productos_publicos;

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
  p.es_estreno,
  p.es_popular,
  p.updated_at
FROM public.productos p
INNER JOIN public.categorias c ON c.id = p.categoria_id
LEFT JOIN public.subcategorias s
  ON s.id = p.subcategoria_id
  AND s.activo = TRUE
WHERE p.publicado = TRUE
  AND p.archivado_en IS NULL
  AND c.activo = TRUE;

REVOKE ALL ON public.vw_productos_publicos FROM PUBLIC;

DO $$
DECLARE
  v_rol TEXT;
BEGIN
  FOREACH v_rol IN ARRAY ARRAY['anon', 'authenticated'] LOOP
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = v_rol) THEN
      EXECUTE format('REVOKE ALL ON public.vw_productos_publicos FROM %I', v_rol);
    END IF;
  END LOOP;
END
$$;

GRANT SELECT ON public.vw_productos_publicos TO web_app, admin_app;

GRANT SELECT (es_estreno, es_popular) ON public.productos TO web_app;
