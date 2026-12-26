-- ============================================================================
-- Migración 006: Roles (web_app, admin_app), permisos mínimos y políticas RLS
-- Idempotente. Sin contraseñas ni secretos embebidos.
-- ============================================================================

-- 1. Creación idempotente de roles de aplicación (sin privilegios de superusuario ni BYPASSRLS)
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'web_app') THEN
    CREATE ROLE web_app NOINHERIT NOLOGIN;
  END IF;

  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'admin_app') THEN
    CREATE ROLE admin_app NOINHERIT NOLOGIN;
  END IF;
END
$$;

-- 2. Revocar accesos por defecto a PUBLIC y a roles anon / authenticated (si existen en Supabase o pruebas)
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM PUBLIC;
REVOKE ALL ON FUNCTION
  public.fn_normalizar_texto(TEXT),
  public.fn_set_updated_at(),
  public.fn_validar_producto(),
  public.fn_subir_multiplo(NUMERIC, INT),
  public.fn_preview_precios(NUMERIC, INT, NUMERIC, UUID[]),
  public.fn_aplicar_precios(NUMERIC, INT, NUMERIC, UUID[], BOOLEAN)
FROM PUBLIC;

DO $$
DECLARE
  v_rol TEXT;
BEGIN
  FOREACH v_rol IN ARRAY ARRAY['anon', 'authenticated'] LOOP
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = v_rol) THEN
      EXECUTE format('REVOKE ALL ON SCHEMA public FROM %I', v_rol);
      EXECUTE format('REVOKE ALL ON ALL TABLES IN SCHEMA public FROM %I', v_rol);
      EXECUTE format('REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM %I', v_rol);
      EXECUTE format('REVOKE ALL ON ALL FUNCTIONS IN SCHEMA public FROM %I', v_rol);
    END IF;
  END LOOP;
END
$$;

-- 3. Limpiar permisos previos de web_app y admin_app antes de re-otorgar mínimos
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM web_app, admin_app;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM web_app, admin_app;
REVOKE ALL ON FUNCTION
  public.fn_normalizar_texto(TEXT),
  public.fn_set_updated_at(),
  public.fn_validar_producto(),
  public.fn_subir_multiplo(NUMERIC, INT),
  public.fn_preview_precios(NUMERIC, INT, NUMERIC, UUID[]),
  public.fn_aplicar_precios(NUMERIC, INT, NUMERIC, UUID[], BOOLEAN)
FROM web_app, admin_app;

GRANT USAGE ON SCHEMA public TO web_app, admin_app;

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_namespace WHERE nspname = 'extensions') THEN
    GRANT USAGE ON SCHEMA extensions TO web_app, admin_app;
  END IF;
END
$$;

-- ============================================================================
-- 4. Permisos mínimos para web_app (100% SOLO LECTURA)
-- - SELECT en las 5 vistas públicas (security_invoker = true).
-- - SELECT restringido a columnas públicas únicamente en tablas base necesarias
--   para resolver dichas vistas (NUNCA costo_calculado, costo_redondeado,
--   margen_override, precio_manual ni tablas de costos/insumos/historial).
-- ============================================================================
GRANT SELECT ON
  public.vw_categorias_publicas,
  public.vw_subcategorias_publicas,
  public.vw_productos_publicos,
  public.vw_producto_imagenes_publicas,
  public.vw_producto_variantes_publicas
TO web_app;

GRANT SELECT (id, nombre, slug, imagen_url, activo)
  ON public.categorias TO web_app;

GRANT SELECT (id, categoria_id, nombre, activo)
  ON public.subcategorias TO web_app;

GRANT SELECT (
  id, codigo, nombre, slug, descripcion,
  categoria_id, subcategoria_id,
  precio_venta, publicado, archivado_en, updated_at
) ON public.productos TO web_app;

GRANT SELECT (id, producto_id, url, orden, es_portada)
  ON public.producto_imagenes TO web_app;

GRANT SELECT (id, producto_id, nombre, color_hex, precio_delta)
  ON public.producto_variantes TO web_app;

-- ============================================================================
-- 5. Permisos mínimos para admin_app
-- - CRUD en tablas de catálogo e insumos.
-- - SELECT/UPDATE en parametros_precio.
-- - SELECT/INSERT en historial_precios (append-only desde app).
-- - SELECT en vistas públicas.
-- - EXECUTE únicamente en las funciones de cálculo y normalización.
-- ============================================================================
GRANT SELECT, INSERT, UPDATE, DELETE ON
  public.categorias,
  public.subcategorias,
  public.insumos,
  public.productos,
  public.producto_componentes,
  public.producto_imagenes,
  public.producto_variantes
TO admin_app;

GRANT SELECT, UPDATE ON public.parametros_precio TO admin_app;
GRANT SELECT, INSERT ON public.historial_precios TO admin_app;

GRANT SELECT ON
  public.vw_categorias_publicas,
  public.vw_subcategorias_publicas,
  public.vw_productos_publicos,
  public.vw_producto_imagenes_publicas,
  public.vw_producto_variantes_publicas
TO admin_app;

GRANT EXECUTE ON FUNCTION
  public.fn_normalizar_texto(TEXT),
  public.fn_subir_multiplo(NUMERIC, INT),
  public.fn_preview_precios(NUMERIC, INT, NUMERIC, UUID[]),
  public.fn_aplicar_precios(NUMERIC, INT, NUMERIC, UUID[], BOOLEAN)
TO admin_app;

-- ============================================================================
-- 6. Políticas RLS explícitas (default-deny para cualquier otro rol sin BYPASSRLS)
-- ============================================================================

-- categorias
DROP POLICY IF EXISTS pol_categorias_web_select ON public.categorias;
CREATE POLICY pol_categorias_web_select ON public.categorias
  FOR SELECT TO web_app
  USING (activo = TRUE);

DROP POLICY IF EXISTS pol_categorias_admin_all ON public.categorias;
CREATE POLICY pol_categorias_admin_all ON public.categorias
  FOR ALL TO admin_app
  USING (TRUE) WITH CHECK (TRUE);

-- subcategorias
DROP POLICY IF EXISTS pol_subcategorias_web_select ON public.subcategorias;
CREATE POLICY pol_subcategorias_web_select ON public.subcategorias
  FOR SELECT TO web_app
  USING (
    activo = TRUE
    AND EXISTS (
      SELECT 1 FROM public.categorias c
      WHERE c.id = subcategorias.categoria_id
        AND c.activo = TRUE
    )
  );

DROP POLICY IF EXISTS pol_subcategorias_admin_all ON public.subcategorias;
CREATE POLICY pol_subcategorias_admin_all ON public.subcategorias
  FOR ALL TO admin_app
  USING (TRUE) WITH CHECK (TRUE);

-- productos
DROP POLICY IF EXISTS pol_productos_web_select ON public.productos;
CREATE POLICY pol_productos_web_select ON public.productos
  FOR SELECT TO web_app
  USING (
    publicado = TRUE
    AND archivado_en IS NULL
    AND EXISTS (
      SELECT 1 FROM public.categorias c
      WHERE c.id = productos.categoria_id
        AND c.activo = TRUE
    )
  );

DROP POLICY IF EXISTS pol_productos_admin_all ON public.productos;
CREATE POLICY pol_productos_admin_all ON public.productos
  FOR ALL TO admin_app
  USING (TRUE) WITH CHECK (TRUE);

-- producto_imagenes
DROP POLICY IF EXISTS pol_producto_imagenes_web_select ON public.producto_imagenes;
CREATE POLICY pol_producto_imagenes_web_select ON public.producto_imagenes
  FOR SELECT TO web_app
  USING (
    EXISTS (
      SELECT 1
      FROM public.productos p
      INNER JOIN public.categorias c ON c.id = p.categoria_id
      WHERE p.id = producto_imagenes.producto_id
        AND p.publicado = TRUE
        AND p.archivado_en IS NULL
        AND c.activo = TRUE
    )
  );

DROP POLICY IF EXISTS pol_producto_imagenes_admin_all ON public.producto_imagenes;
CREATE POLICY pol_producto_imagenes_admin_all ON public.producto_imagenes
  FOR ALL TO admin_app
  USING (TRUE) WITH CHECK (TRUE);

-- producto_variantes
DROP POLICY IF EXISTS pol_producto_variantes_web_select ON public.producto_variantes;
CREATE POLICY pol_producto_variantes_web_select ON public.producto_variantes
  FOR SELECT TO web_app
  USING (
    EXISTS (
      SELECT 1
      FROM public.productos p
      INNER JOIN public.categorias c ON c.id = p.categoria_id
      WHERE p.id = producto_variantes.producto_id
        AND p.publicado = TRUE
        AND p.archivado_en IS NULL
        AND c.activo = TRUE
    )
  );

DROP POLICY IF EXISTS pol_producto_variantes_admin_all ON public.producto_variantes;
CREATE POLICY pol_producto_variantes_admin_all ON public.producto_variantes
  FOR ALL TO admin_app
  USING (TRUE) WITH CHECK (TRUE);

-- insumos (solo admin_app)
DROP POLICY IF EXISTS pol_insumos_admin_all ON public.insumos;
CREATE POLICY pol_insumos_admin_all ON public.insumos
  FOR ALL TO admin_app
  USING (TRUE) WITH CHECK (TRUE);

-- producto_componentes (solo admin_app)
DROP POLICY IF EXISTS pol_producto_componentes_admin_all ON public.producto_componentes;
CREATE POLICY pol_producto_componentes_admin_all ON public.producto_componentes
  FOR ALL TO admin_app
  USING (TRUE) WITH CHECK (TRUE);

-- parametros_precio (solo admin_app)
DROP POLICY IF EXISTS pol_parametros_precio_admin_select ON public.parametros_precio;
CREATE POLICY pol_parametros_precio_admin_select ON public.parametros_precio
  FOR SELECT TO admin_app
  USING (TRUE);

DROP POLICY IF EXISTS pol_parametros_precio_admin_update ON public.parametros_precio;
CREATE POLICY pol_parametros_precio_admin_update ON public.parametros_precio
  FOR UPDATE TO admin_app
  USING (id = 1) WITH CHECK (id = 1);

-- historial_precios (solo admin_app: lectura e inserción)
DROP POLICY IF EXISTS pol_historial_precios_admin_select ON public.historial_precios;
CREATE POLICY pol_historial_precios_admin_select ON public.historial_precios
  FOR SELECT TO admin_app
  USING (TRUE);

DROP POLICY IF EXISTS pol_historial_precios_admin_insert ON public.historial_precios;
CREATE POLICY pol_historial_precios_admin_insert ON public.historial_precios
  FOR INSERT TO admin_app
  WITH CHECK (TRUE);
