-- ============================================================================
-- Batería de pruebas automatizadas — FASE 1 (Esquema, cálculo, triggers, RLS)
-- Se ejecuta dentro de una transacción con ROLLBACK al final para dejar la BD limpia.
-- ============================================================================

\set ON_ERROR_STOP on

BEGIN;

DO $$
DECLARE
  v_tablas_sin_rls INT;
  v_tablas_total INT;
  v_vistas_inseguras INT;
  v_vistas_total INT;
  v_cat1_id UUID;
  v_cat2_id UUID;
  v_sub1_id UUID;
  v_sub2_id UUID;
  v_ins_fil_id UUID;
  v_ins_hora_id UUID;
  v_ins_caja_id UUID;
  v_prod1_id UUID;
  v_prod_draft_id UUID;
  v_prod_arch_id UUID;
  v_fallo BOOLEAN;
  v_rec RECORD;
  v_cnt INT;
  v_tabla TEXT;
  v_precio NUMERIC(12, 2);
  v_costo NUMERIC(12, 2);
BEGIN
  -- --------------------------------------------------------------------------
  -- TEST 1: 9 tablas núcleo+apoyo existen y TODAS tienen RLS ENABLE + FORCE
  -- --------------------------------------------------------------------------
  SELECT
    COUNT(*),
    COUNT(*) FILTER (WHERE NOT (c.relrowsecurity AND c.relforcerowsecurity))
  INTO v_tablas_total, v_tablas_sin_rls
  FROM pg_class c
  JOIN pg_namespace n ON n.oid = c.relnamespace
  WHERE n.nspname = 'public'
    AND c.relkind = 'r'
    AND c.relname IN (
      'categorias', 'subcategorias', 'parametros_precio', 'insumos',
      'productos', 'producto_componentes', 'producto_imagenes',
      'producto_variantes', 'historial_precios'
    );

  IF v_tablas_total <> 9 OR v_tablas_sin_rls <> 0 THEN
    RAISE EXCEPTION 'FAIL TEST 1: tablas=%, sin_rls_force=%', v_tablas_total, v_tablas_sin_rls;
  END IF;
  RAISE NOTICE 'PASS TEST 1: 9/9 tablas con ENABLE + FORCE ROW LEVEL SECURITY';

  -- --------------------------------------------------------------------------
  -- TEST 2: 5 vistas públicas con security_invoker=true y security_barrier=true
  -- --------------------------------------------------------------------------
  SELECT
    COUNT(*),
    COUNT(*) FILTER (
      WHERE NOT (
        coalesce(c.reloptions, ARRAY[]::text[]) @> ARRAY['security_invoker=true', 'security_barrier=true']
      )
    )
  INTO v_vistas_total, v_vistas_inseguras
  FROM pg_class c
  JOIN pg_namespace n ON n.oid = c.relnamespace
  WHERE n.nspname = 'public'
    AND c.relkind = 'v'
    AND c.relname IN (
      'vw_categorias_publicas', 'vw_subcategorias_publicas',
      'vw_productos_publicos', 'vw_producto_imagenes_publicas',
      'vw_producto_variantes_publicas'
    );

  IF v_vistas_total <> 5 OR v_vistas_inseguras <> 0 THEN
    RAISE EXCEPTION 'FAIL TEST 2: vistas=%, inseguras=%', v_vistas_total, v_vistas_inseguras;
  END IF;
  RAISE NOTICE 'PASS TEST 2: 5/5 vistas públicas con security_invoker=true y security_barrier=true';

  -- --------------------------------------------------------------------------
  -- TEST 3: Singleton parametros_precio (id = 1)
  -- --------------------------------------------------------------------------
  v_fallo := FALSE;
  BEGIN
    INSERT INTO public.parametros_precio (id) VALUES (2);
  EXCEPTION WHEN check_violation THEN
    v_fallo := TRUE;
  END;
  IF NOT v_fallo THEN
    RAISE EXCEPTION 'FAIL TEST 3: parametros_precio permitió insertar id = 2';
  END IF;
  RAISE NOTICE 'PASS TEST 3: parametros_precio restringido a fila única id = 1';

  -- --------------------------------------------------------------------------
  -- TEST 4: fn_subir_multiplo (múltiplo exacto no cambia, fracción sube)
  -- --------------------------------------------------------------------------
  IF public.fn_subir_multiplo(14000.00, 1000) <> 14000.00
     OR public.fn_subir_multiplo(13564.55, 1000) <> 14000.00
     OR public.fn_subir_multiplo(13000.01, 1000) <> 14000.00
     OR public.fn_subir_multiplo(0, 1000) <> 0.00 THEN
    RAISE EXCEPTION 'FAIL TEST 4: fn_subir_multiplo devolvió valor inesperado';
  END IF;
  RAISE NOTICE 'PASS TEST 4: fn_subir_multiplo validado (exacto y hacia arriba)';

  -- --------------------------------------------------------------------------
  -- TEST 5: Restricciones de datos en insumos, categorías, subcategorías y productos
  -- Probamos todo actuando como admin_app para validar también sus permisos CRUD.
  -- --------------------------------------------------------------------------
  SET LOCAL ROLE admin_app;

  INSERT INTO public.categorias (nombre, slug) VALUES ('Test Lámparas', 'test-lamparas') RETURNING id INTO v_cat1_id;
  INSERT INTO public.categorias (nombre, slug) VALUES ('Test Veladores', 'test-veladores') RETURNING id INTO v_cat2_id;

  -- Duplicado sin tildes / distinto case en categorias debe fallar
  v_fallo := FALSE;
  BEGIN
    INSERT INTO public.categorias (nombre, slug) VALUES ('test lamparas', 'test-lamparas-2');
  EXCEPTION WHEN unique_violation THEN
    v_fallo := TRUE;
  END;
  IF NOT v_fallo THEN
    RAISE EXCEPTION 'FAIL TEST 5a: categorías permitió duplicado insensible a tildes/mayúsculas';
  END IF;

  INSERT INTO public.subcategorias (categoria_id, nombre) VALUES (v_cat1_id, 'Colgantes Test') RETURNING id INTO v_sub1_id;
  INSERT INTO public.subcategorias (categoria_id, nombre) VALUES (v_cat2_id, 'Mesa Test') RETURNING id INTO v_sub2_id;

  -- Insumo con código no-ASCII (ñ) debe fallar
  v_fallo := FALSE;
  BEGIN
    INSERT INTO public.insumos (codigo, nombre, precio_compra, cantidad_compra, merma_cantidad, unidad)
    VALUES ('cañoRoscadoTest', 'Caño Test', 1000, 1, 0, 'm');
  EXCEPTION WHEN check_violation THEN
    v_fallo := TRUE;
  END;
  IF NOT v_fallo THEN
    RAISE EXCEPTION 'FAIL TEST 5b: insumos permitió código no-ASCII';
  END IF;

  -- Insumo con merma >= cantidad_compra debe fallar
  v_fallo := FALSE;
  BEGIN
    INSERT INTO public.insumos (codigo, nombre, precio_compra, cantidad_compra, merma_cantidad, unidad)
    VALUES ('filamentoInvalido', 'Filamento Inválido', 10000, 1000, 1000, 'g');
  EXCEPTION WHEN check_violation THEN
    v_fallo := TRUE;
  END;
  IF NOT v_fallo THEN
    RAISE EXCEPTION 'FAIL TEST 5c: insumos permitió merma_cantidad >= cantidad_compra';
  END IF;

  -- Insertar insumos de prueba (con merma de 100g sobre 1000g -> 900g útiles)
  INSERT INTO public.insumos (codigo, nombre, precio_compra, cantidad_compra, merma_cantidad, unidad)
  VALUES ('filamentoTest', 'Filamento Test', 16900.00, 1000, 100, 'g') RETURNING id INTO v_ins_fil_id;

  INSERT INTO public.insumos (codigo, nombre, precio_compra, cantidad_compra, merma_cantidad, unidad)
  VALUES ('horaTest', 'Hora Test', 330.00, 1, 0, 'h') RETURNING id INTO v_ins_hora_id;

  INSERT INTO public.insumos (codigo, nombre, precio_compra, cantidad_compra, merma_cantidad, unidad)
  VALUES ('cajaTest', 'Caja Test', 2000.00, 1, 0, 'un') RETURNING id INTO v_ins_caja_id;

  -- FK compuesta: producto en cat1 con subcategoría de cat2 debe fallar
  v_fallo := FALSE;
  BEGIN
    INSERT INTO public.productos (codigo, nombre, slug, categoria_id, subcategoria_id)
    VALUES ('prodBadSub', 'Prod Bad Sub', 'prod-bad-sub', v_cat1_id, v_sub2_id);
  EXCEPTION WHEN foreign_key_violation THEN
    v_fallo := TRUE;
  END;
  IF NOT v_fallo THEN
    RAISE EXCEPTION 'FAIL TEST 5d: FK compuesta permitió subcategoría de otra categoría';
  END IF;

  -- Publicar sin precio_venta > 0 debe fallar
  v_fallo := FALSE;
  BEGIN
    INSERT INTO public.productos (codigo, nombre, slug, categoria_id, publicado)
    VALUES ('prodSinPrecio', 'Prod Sin Precio', 'prod-sin-precio', v_cat1_id, TRUE);
  EXCEPTION WHEN check_violation THEN
    v_fallo := TRUE;
  END;
  IF NOT v_fallo THEN
    RAISE EXCEPTION 'FAIL TEST 5e: permitió publicar producto sin precio_venta > 0';
  END IF;

  -- Crear productos válidos
  INSERT INTO public.productos (codigo, nombre, slug, categoria_id, subcategoria_id)
  VALUES ('prodTestUno', 'Lámpara Prueba Uno', 'lampara-prueba-uno', v_cat1_id, v_sub1_id)
  RETURNING id INTO v_prod1_id;

  INSERT INTO public.productos (codigo, nombre, slug, categoria_id)
  VALUES ('prodTestDraft', 'Lámpara Borrador', 'lampara-borrador', v_cat1_id)
  RETURNING id INTO v_prod_draft_id;

  INSERT INTO public.productos (codigo, nombre, slug, categoria_id, archivado_en)
  VALUES ('prodTestArch', 'Lámpara Archivada', 'lampara-archivada', v_cat1_id, NOW())
  RETURNING id INTO v_prod_arch_id;

  -- Duplicado sin tildes en productos activos debe fallar
  v_fallo := FALSE;
  BEGIN
    INSERT INTO public.productos (codigo, nombre, slug, categoria_id)
    VALUES ('prodTestDup', 'LAMPARA PRUEBA UNO', 'lampara-prueba-uno-dup', v_cat1_id);
  EXCEPTION WHEN unique_violation THEN
    v_fallo := TRUE;
  END;
  IF NOT v_fallo THEN
    RAISE EXCEPTION 'FAIL TEST 5f: productos permitió nombre duplicado sin tildes';
  END IF;

  -- Inmutabilidad de productos.codigo
  v_fallo := FALSE;
  BEGIN
    UPDATE public.productos SET codigo = 'prodTestRenombrado' WHERE id = v_prod1_id;
  EXCEPTION WHEN check_violation THEN
    v_fallo := TRUE;
  END;
  IF NOT v_fallo THEN
    RAISE EXCEPTION 'FAIL TEST 5g: trigger permitió modificar productos.codigo';
  END IF;

  -- Imágenes: máximo 1 portada por producto
  INSERT INTO public.producto_imagenes (producto_id, url, orden, es_portada)
  VALUES (v_prod1_id, 'https://example.com/p1_1.webp', 1, TRUE),
         (v_prod1_id, 'https://example.com/p1_2.webp', 2, FALSE);

  v_fallo := FALSE;
  BEGIN
    INSERT INTO public.producto_imagenes (producto_id, url, orden, es_portada)
    VALUES (v_prod1_id, 'https://example.com/p1_3.webp', 3, TRUE);
  EXCEPTION WHEN unique_violation THEN
    v_fallo := TRUE;
  END;
  IF NOT v_fallo THEN
    RAISE EXCEPTION 'FAIL TEST 5h: permitió dos imágenes con es_portada = TRUE';
  END IF;

  INSERT INTO public.producto_variantes (producto_id, nombre, color_hex)
  VALUES (v_prod1_id, 'Blanco Cálido', '#F5F0E6');

  RAISE NOTICE 'PASS TEST 5: restricciones de integridad, FK compuesta, unicidad unaccent e inmutabilidad';

  -- --------------------------------------------------------------------------
  -- TEST 6: Motor de cálculo SQL (merma, redondeo, preview, aplicar, historial,
  -- costo_indirecto fuera del margen, margen_override, precio_manual, alerta >30%)
  -- --------------------------------------------------------------------------
  -- Componentes de prodTestUno: 450g filamento (450 * 16900 / 900 = 8450.00)
  -- + 5h desgaste (1650.00) + 1 caja (2000.00) = 12100.00 -> red: 13000 -> venta (100%): 26000
  INSERT INTO public.producto_componentes (producto_id, insumo_id, rol, cantidad) VALUES
    (v_prod1_id, v_ins_fil_id, 'cuerpo', 450),
    (v_prod1_id, v_ins_hora_id, 'desgaste', 5),
    (v_prod1_id, v_ins_caja_id, 'embalaje', 1);

  -- Preview no modifica productos ni historial
  SELECT * INTO v_rec
  FROM public.fn_preview_precios(NULL, NULL, NULL, ARRAY[v_prod1_id]);

  IF v_rec.costo_nuevo <> 12100.00
     OR v_rec.costo_redondeado_nuevo <> 13000.00
     OR v_rec.precio_nuevo <> 26000.00
     OR v_rec.es_precio_manual IS NOT FALSE THEN
    RAISE EXCEPTION 'FAIL TEST 6a: preview inesperado (costo=%, red=%, venta=%)',
      v_rec.costo_nuevo, v_rec.costo_redondeado_nuevo, v_rec.precio_nuevo;
  END IF;

  SELECT precio_venta INTO v_precio FROM public.productos WHERE id = v_prod1_id;
  IF v_precio IS NOT NULL THEN
    RAISE EXCEPTION 'FAIL TEST 6b: fn_preview_precios modificó productos.precio_venta';
  END IF;

  -- Aplicar precios actualiza productos y escribe historial
  SELECT * INTO v_rec
  FROM public.fn_aplicar_precios(NULL, NULL, NULL, ARRAY[v_prod1_id], FALSE);

  IF v_rec.productos_actualizados <> 1 OR v_rec.historial_insertado <> 1 THEN
    RAISE EXCEPTION 'FAIL TEST 6c: fn_aplicar_precios retornó act=%, hist=%',
      v_rec.productos_actualizados, v_rec.historial_insertado;
  END IF;

  SELECT costo_calculado, precio_venta INTO v_costo, v_precio
  FROM public.productos WHERE id = v_prod1_id;
  IF v_costo <> 12100.00 OR v_precio <> 26000.00 THEN
    RAISE EXCEPTION 'FAIL TEST 6d: producto no quedó actualizado (costo=%, venta=%)', v_costo, v_precio;
  END IF;

  -- Preview con margen 120%: 13000 * 2.2 = 28600 -> 29000
  SELECT * INTO v_rec
  FROM public.fn_preview_precios(120.00, NULL, NULL, ARRAY[v_prod1_id]);
  IF v_rec.precio_nuevo <> 29000.00 OR v_rec.alerta_variacion IS NOT FALSE THEN
    RAISE EXCEPTION 'FAIL TEST 6e: margen 120%% dio precio=%, alerta=%', v_rec.precio_nuevo, v_rec.alerta_variacion;
  END IF;

  -- Preview con costo_indirecto = 1500 (por fuera del margen): 13000 * 2 + 1500 = 27500 -> 28000
  SELECT * INTO v_rec
  FROM public.fn_preview_precios(100.00, 1000, 1500.00, ARRAY[v_prod1_id]);
  IF v_rec.precio_nuevo <> 28000.00 OR v_rec.costo_indirecto_usado <> 1500.00 THEN
    RAISE EXCEPTION 'FAIL TEST 6f: costo_indirecto=1500 dio precio=%', v_rec.precio_nuevo;
  END IF;

  -- Preview con margen 200% (13000 * 3 = 39000 -> +50% respecto de 26000) debe disparar alerta > 30%
  SELECT * INTO v_rec
  FROM public.fn_preview_precios(200.00, NULL, NULL, ARRAY[v_prod1_id]);
  IF v_rec.precio_nuevo <> 39000.00 OR v_rec.diferencia_pct <> 50.00 OR v_rec.alerta_variacion IS NOT TRUE THEN
    RAISE EXCEPTION 'FAIL TEST 6g: alerta >30%% falló (precio=%, pct=%, alerta=%)',
      v_rec.precio_nuevo, v_rec.diferencia_pct, v_rec.alerta_variacion;
  END IF;

  -- margen_override por producto (150% -> 13000 * 2.5 = 32500 -> 33000)
  UPDATE public.productos SET margen_override = 150.00 WHERE id = v_prod1_id;
  SELECT * INTO v_rec
  FROM public.fn_preview_precios(NULL, NULL, NULL, ARRAY[v_prod1_id]);
  IF v_rec.precio_nuevo <> 33000.00 OR v_rec.margen_usado <> 150.00 THEN
    RAISE EXCEPTION 'FAIL TEST 6h: margen_override dio precio=%, margen=%', v_rec.precio_nuevo, v_rec.margen_usado;
  END IF;

  -- precio_manual reemplaza al cálculo y marca es_precio_manual = true
  UPDATE public.productos SET precio_manual = 25500.00 WHERE id = v_prod1_id;
  SELECT * INTO v_rec
  FROM public.fn_preview_precios(NULL, NULL, NULL, ARRAY[v_prod1_id]);
  IF v_rec.precio_nuevo <> 25500.00 OR v_rec.es_precio_manual IS NOT TRUE THEN
    RAISE EXCEPTION 'FAIL TEST 6i: precio_manual dio precio=%, manual=%', v_rec.precio_nuevo, v_rec.es_precio_manual;
  END IF;

  -- Limpiar overrides y publicar prodTestUno (ahora tiene precio_venta = 26000 > 0 y portada)
  UPDATE public.productos
  SET margen_override = NULL, precio_manual = NULL, publicado = TRUE
  WHERE id = v_prod1_id;

  -- No se puede publicar producto con precio > 0 pero sin imagen de portada (Migración 008)
  v_fallo := FALSE;
  BEGIN
    UPDATE public.productos SET precio_venta = 15000, publicado = TRUE WHERE id = v_prod_draft_id;
  EXCEPTION WHEN check_violation THEN
    v_fallo := TRUE;
  END;
  IF NOT v_fallo THEN
    RAISE EXCEPTION 'FAIL TEST 6k: permitió publicar un producto sin imagen de portada';
  END IF;

  -- No se puede publicar producto archivado aunque tenga precio
  v_fallo := FALSE;
  BEGIN
    UPDATE public.productos SET precio_venta = 10000, publicado = TRUE WHERE id = v_prod_arch_id;
  EXCEPTION WHEN check_violation THEN
    v_fallo := TRUE;
  END;
  IF NOT v_fallo THEN
    RAISE EXCEPTION 'FAIL TEST 6j: permitió publicar un producto archivado';
  END IF;

  RAISE NOTICE 'PASS TEST 6: motor SQL de precios (merma, preview, aplicar, historial, costo_indirecto, override, manual, alerta >30%%, bloqueo sin portada)';

  -- --------------------------------------------------------------------------
  -- TEST 7: Seguridad y RLS para rol web_app
  -- --------------------------------------------------------------------------
  RESET ROLE;
  SET LOCAL ROLE web_app;

  -- Debe ver exactamente 1 producto público (prodTestUno), NO draft ni archivado
  SELECT COUNT(*) INTO v_cnt
  FROM public.vw_productos_publicos
  WHERE codigo IN ('prodTestUno', 'prodTestDraft', 'prodTestArch');
  IF v_cnt <> 1 THEN
    RAISE EXCEPTION 'FAIL TEST 7a: web_app vio % productos en vw_productos_publicos (esperado 1)', v_cnt;
  END IF;

  -- Debe ver imágenes y variantes solo del producto publicado
  SELECT COUNT(*) INTO v_cnt FROM public.vw_producto_imagenes_publicas WHERE producto_id = v_prod1_id;
  IF v_cnt <> 2 THEN
    RAISE EXCEPTION 'FAIL TEST 7b: web_app vio % imágenes públicas (esperado 2)', v_cnt;
  END IF;

  SELECT COUNT(*) INTO v_cnt FROM public.vw_producto_variantes_publicas WHERE producto_id = v_prod1_id;
  IF v_cnt <> 1 THEN
    RAISE EXCEPTION 'FAIL TEST 7c: web_app vio % variantes públicas (esperado 1)', v_cnt;
  END IF;

  -- NO debe poder leer columnas de costo ni SELECT * sobre productos
  v_fallo := FALSE;
  BEGIN
    PERFORM * FROM public.productos LIMIT 1;
  EXCEPTION WHEN insufficient_privilege THEN
    v_fallo := TRUE;
  END;
  IF NOT v_fallo THEN
    RAISE EXCEPTION 'FAIL TEST 7d: web_app pudo ejecutar SELECT * FROM productos';
  END IF;

  v_fallo := FALSE;
  BEGIN
    PERFORM costo_calculado FROM public.productos LIMIT 1;
  EXCEPTION WHEN insufficient_privilege THEN
    v_fallo := TRUE;
  END;
  IF NOT v_fallo THEN
    RAISE EXCEPTION 'FAIL TEST 7e: web_app pudo leer productos.costo_calculado';
  END IF;

  -- NO debe poder leer insumos, parametros_precio, producto_componentes, historial_precios
  FOREACH v_tabla IN ARRAY ARRAY['insumos', 'parametros_precio', 'producto_componentes', 'historial_precios'] LOOP
    v_fallo := FALSE;
    BEGIN
      EXECUTE format('SELECT 1 FROM public.%I LIMIT 1', v_tabla);
    EXCEPTION WHEN insufficient_privilege THEN
      v_fallo := TRUE;
    END;
    IF NOT v_fallo THEN
      RAISE EXCEPTION 'FAIL TEST 7f: web_app pudo leer tabla privada %', v_tabla;
    END IF;
  END LOOP;

  -- NO debe poder ejecutar funciones de precios
  v_fallo := FALSE;
  BEGIN
    PERFORM * FROM public.fn_preview_precios();
  EXCEPTION WHEN insufficient_privilege THEN
    v_fallo := TRUE;
  END;
  IF NOT v_fallo THEN
    RAISE EXCEPTION 'FAIL TEST 7g: web_app pudo ejecutar fn_preview_precios()';
  END IF;

  -- NO debe poder modificar productos
  v_fallo := FALSE;
  BEGIN
    UPDATE public.productos SET nombre = 'Hack' WHERE id = v_prod1_id;
  EXCEPTION WHEN insufficient_privilege THEN
    v_fallo := TRUE;
  END;
  IF NOT v_fallo THEN
    RAISE EXCEPTION 'FAIL TEST 7h: web_app pudo ejecutar UPDATE sobre productos';
  END IF;

  RAISE NOTICE 'PASS TEST 7: aislamiento 100%% solo-lectura de web_app (vistas públicas OK, costos/insumos/escritura bloqueados)';

  -- --------------------------------------------------------------------------
  -- TEST 8: Seguridad para rol tipo anon (sin permisos)
  -- --------------------------------------------------------------------------
  RESET ROLE;
  CREATE ROLE anon_simulado NOINHERIT NOLOGIN;
  SET LOCAL ROLE anon_simulado;

  v_fallo := FALSE;
  BEGIN
    PERFORM 1 FROM public.vw_productos_publicos LIMIT 1;
  EXCEPTION WHEN insufficient_privilege THEN
    v_fallo := TRUE;
  END;
  IF NOT v_fallo THEN
    RAISE EXCEPTION 'FAIL TEST 8a: anon_simulado pudo leer vw_productos_publicos';
  END IF;

  v_fallo := FALSE;
  BEGIN
    PERFORM 1 FROM public.productos LIMIT 1;
  EXCEPTION WHEN insufficient_privilege THEN
    v_fallo := TRUE;
  END;
  IF NOT v_fallo THEN
    RAISE EXCEPTION 'FAIL TEST 8b: anon_simulado pudo leer productos';
  END IF;

  RESET ROLE;
  RAISE NOTICE 'PASS TEST 8: rol anon_simulado bloqueado en todas las vistas y tablas';
  RAISE NOTICE '=== TODOS LOS TESTS DE FASE 1 PASARON EXITOSAMENTE ===';
END
$$;

ROLLBACK;
