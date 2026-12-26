-- ============================================================================
-- Migración 005: Vistas públicas seguras (security_invoker + security_barrier)
-- y activación de Row Level Security (ENABLE + FORCE) en TODAS las tablas.
-- Idempotente.
-- ============================================================================

-- 1. Vistas públicas para la web (nunca exponen costos, márgenes ni insumos).
-- Se crean con security_invoker = true y security_barrier = true para cumplir
-- con PostgreSQL 15+/18 y Supabase Security Advisor (regla security_definer_view).

CREATE OR REPLACE VIEW public.vw_categorias_publicas
WITH (security_invoker = true, security_barrier = true) AS
SELECT
  c.id,
  c.nombre,
  c.slug,
  c.imagen_url
FROM public.categorias c
WHERE c.activo = TRUE;

CREATE OR REPLACE VIEW public.vw_subcategorias_publicas
WITH (security_invoker = true, security_barrier = true) AS
SELECT
  s.id,
  s.categoria_id,
  s.nombre
FROM public.subcategorias s
INNER JOIN public.categorias c ON c.id = s.categoria_id
WHERE s.activo = TRUE
  AND c.activo = TRUE;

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
  p.updated_at
FROM public.productos p
INNER JOIN public.categorias c ON c.id = p.categoria_id
LEFT JOIN public.subcategorias s
  ON s.id = p.subcategoria_id
  AND s.activo = TRUE
WHERE p.publicado = TRUE
  AND p.archivado_en IS NULL
  AND c.activo = TRUE;

CREATE OR REPLACE VIEW public.vw_producto_imagenes_publicas
WITH (security_invoker = true, security_barrier = true) AS
SELECT
  img.id,
  img.producto_id,
  img.url,
  img.orden,
  img.es_portada
FROM public.producto_imagenes img
INNER JOIN public.productos p ON p.id = img.producto_id
INNER JOIN public.categorias c ON c.id = p.categoria_id
WHERE p.publicado = TRUE
  AND p.archivado_en IS NULL
  AND c.activo = TRUE;

DROP VIEW IF EXISTS public.vw_producto_variantes_publicas;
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

-- 2. Habilitar y forzar RLS en TODAS las tablas del esquema (9/9).
ALTER TABLE public.categorias ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.categorias FORCE ROW LEVEL SECURITY;

ALTER TABLE public.subcategorias ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.subcategorias FORCE ROW LEVEL SECURITY;

ALTER TABLE public.parametros_precio ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.parametros_precio FORCE ROW LEVEL SECURITY;

ALTER TABLE public.insumos ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.insumos FORCE ROW LEVEL SECURITY;

ALTER TABLE public.productos ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.productos FORCE ROW LEVEL SECURITY;

ALTER TABLE public.producto_componentes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.producto_componentes FORCE ROW LEVEL SECURITY;

ALTER TABLE public.producto_imagenes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.producto_imagenes FORCE ROW LEVEL SECURITY;

ALTER TABLE public.producto_variantes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.producto_variantes FORCE ROW LEVEL SECURITY;

ALTER TABLE public.historial_precios ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.historial_precios FORCE ROW LEVEL SECURITY;
