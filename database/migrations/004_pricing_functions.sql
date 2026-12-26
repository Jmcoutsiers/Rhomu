-- ============================================================================
-- Migración 004: Motor SQL exclusivo de cálculo y aplicación de precios
-- Toda la aritmética usa NUMERIC (nunca float).
-- Idempotente: utiliza CREATE OR REPLACE FUNCTION.
-- ============================================================================

-- Redondeo hacia arriba al múltiplo entero positivo indicado (un múltiplo exacto no cambia).
CREATE OR REPLACE FUNCTION public.fn_subir_multiplo(
  p_valor NUMERIC,
  p_multiplo INT
)
RETURNS NUMERIC(12, 2)
LANGUAGE plpgsql
IMMUTABLE
PARALLEL SAFE
STRICT
SET search_path = ''
AS $$
BEGIN
  IF p_multiplo <= 0 THEN
    RAISE EXCEPTION 'redondeo_multiplo debe ser mayor a 0 (recibido: %).', p_multiplo
      USING ERRCODE = 'invalid_parameter_value';
  END IF;

  RETURN ROUND(CEIL(p_valor / p_multiplo::NUMERIC) * p_multiplo::NUMERIC, 2);
END;
$$;

COMMENT ON FUNCTION public.fn_subir_multiplo(NUMERIC, INT) IS
  'Redondea hacia arriba al múltiplo indicado (ej. 1000). Si el valor ya es múltiplo exacto, no cambia.';

-- ============================================================================
-- fn_preview_precios:
-- Calcula el nuevo costo y precio sin modificar ninguna tabla.
-- Permite simular cambios de margen, redondeo o costo indirecto, o filtrar por
-- productos específicos. Marca alerta_variacion = TRUE si |diferencia_pct| > 30%.
-- ============================================================================
CREATE OR REPLACE FUNCTION public.fn_preview_precios(
  p_margen_pct NUMERIC(6, 2) DEFAULT NULL,
  p_redondeo_multiplo INT DEFAULT NULL,
  p_costo_indirecto NUMERIC(12, 2) DEFAULT NULL,
  p_producto_ids UUID[] DEFAULT NULL
)
RETURNS TABLE (
  producto_id UUID,
  codigo TEXT,
  nombre TEXT,
  costo_actual NUMERIC(12, 2),
  costo_nuevo NUMERIC(12, 2),
  costo_redondeado_actual NUMERIC(12, 2),
  costo_redondeado_nuevo NUMERIC(12, 2),
  precio_actual NUMERIC(12, 2),
  precio_nuevo NUMERIC(12, 2),
  diferencia_pesos NUMERIC(12, 2),
  diferencia_pct NUMERIC(8, 2),
  alerta_variacion BOOLEAN,
  margen_usado NUMERIC(6, 2),
  costo_indirecto_usado NUMERIC(12, 2),
  es_precio_manual BOOLEAN,
  cambia_precio BOOLEAN
)
LANGUAGE plpgsql
STABLE
SET search_path = ''
AS $$
DECLARE
  v_margen_base NUMERIC(6, 2);
  v_redondeo INT;
  v_costo_indirecto NUMERIC(12, 2);
BEGIN
  SELECT
    COALESCE(p_margen_pct, pp.margen_ganancia_pct),
    COALESCE(p_redondeo_multiplo, pp.redondeo_multiplo),
    COALESCE(p_costo_indirecto, pp.costo_indirecto)
  INTO v_margen_base, v_redondeo, v_costo_indirecto
  FROM public.parametros_precio pp
  WHERE pp.id = 1;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'No existe la fila de configuración en parametros_precio (id = 1).';
  END IF;

  IF v_margen_base < 0 THEN
    RAISE EXCEPTION 'El margen de ganancia no puede ser negativo (%).', v_margen_base
      USING ERRCODE = 'invalid_parameter_value';
  END IF;

  IF v_redondeo <= 0 THEN
    RAISE EXCEPTION 'El múltiplo de redondeo debe ser mayor a 0 (%).', v_redondeo
      USING ERRCODE = 'invalid_parameter_value';
  END IF;

  IF v_costo_indirecto < 0 THEN
    RAISE EXCEPTION 'El costo indirecto no puede ser negativo (%).', v_costo_indirecto
      USING ERRCODE = 'invalid_parameter_value';
  END IF;

  RETURN QUERY
  WITH costos AS (
    SELECT
      p.id,
      p.codigo,
      p.nombre,
      p.costo_calculado AS costo_actual,
      p.costo_redondeado AS costo_redondeado_actual,
      p.precio_venta AS precio_actual,
      p.precio_manual,
      COALESCE(p.margen_override, v_margen_base) AS margen_efectivo,
      ROUND(
        COALESCE(
          SUM(
            pc.cantidad * (i.precio_compra / (i.cantidad_compra - i.merma_cantidad))
          ),
          0::NUMERIC
        ),
        2
      )::NUMERIC(12, 2) AS costo_directo
    FROM public.productos p
    LEFT JOIN public.producto_componentes pc ON pc.producto_id = p.id
    LEFT JOIN public.insumos i ON i.id = pc.insumo_id
    WHERE p.archivado_en IS NULL
      AND (p_producto_ids IS NULL OR p.id = ANY(p_producto_ids))
    GROUP BY
      p.id, p.codigo, p.nombre,
      p.costo_calculado, p.costo_redondeado, p.precio_venta,
      p.precio_manual, p.margen_override
  ),
  calculados AS (
    SELECT
      c.id,
      c.codigo,
      c.nombre,
      c.costo_actual,
      c.costo_directo AS costo_nuevo,
      c.costo_redondeado_actual,
      public.fn_subir_multiplo(c.costo_directo, v_redondeo) AS costo_redondeado_nuevo,
      c.precio_actual,
      c.margen_efectivo,
      (c.precio_manual IS NOT NULL) AS es_precio_manual,
      COALESCE(
        c.precio_manual,
        public.fn_subir_multiplo(
          public.fn_subir_multiplo(c.costo_directo, v_redondeo)
            * (1::NUMERIC + (c.margen_efectivo / 100::NUMERIC))
            + v_costo_indirecto,
          v_redondeo
        )
      )::NUMERIC(12, 2) AS precio_nuevo
    FROM costos c
  )
  SELECT
    cal.id AS producto_id,
    cal.codigo,
    cal.nombre,
    cal.costo_actual,
    cal.costo_nuevo,
    cal.costo_redondeado_actual,
    cal.costo_redondeado_nuevo,
    cal.precio_actual,
    cal.precio_nuevo,
    (cal.precio_nuevo - COALESCE(cal.precio_actual, 0::NUMERIC))::NUMERIC(12, 2) AS diferencia_pesos,
    CASE
      WHEN cal.precio_actual IS NULL OR cal.precio_actual = 0 THEN NULL::NUMERIC(8, 2)
      ELSE ROUND(((cal.precio_nuevo - cal.precio_actual) / cal.precio_actual) * 100::NUMERIC, 2)::NUMERIC(8, 2)
    END AS diferencia_pct,
    CASE
      WHEN cal.precio_actual IS NOT NULL
        AND cal.precio_actual > 0
        AND ABS((cal.precio_nuevo - cal.precio_actual) / cal.precio_actual) > 0.30
      THEN TRUE
      ELSE FALSE
    END AS alerta_variacion,
    cal.margen_efectivo AS margen_usado,
    v_costo_indirecto AS costo_indirecto_usado,
    cal.es_precio_manual,
    (
      cal.precio_actual IS DISTINCT FROM cal.precio_nuevo
      OR cal.costo_actual IS DISTINCT FROM cal.costo_nuevo
      OR cal.costo_redondeado_actual IS DISTINCT FROM cal.costo_redondeado_nuevo
    ) AS cambia_precio
  FROM calculados cal
  ORDER BY cal.codigo;
END;
$$;

COMMENT ON FUNCTION public.fn_preview_precios(NUMERIC, INT, NUMERIC, UUID[]) IS
  'Previsualiza costos y precios sin modificar datos. Fórmula: costo_unitario = precio_compra / (cantidad_compra - merma_cantidad), costo_redondeado = ceil_multiplo(costo), precio_venta = ceil_multiplo(costo_redondeado * (1 + margen/100) + costo_indirecto).';

-- ============================================================================
-- fn_aplicar_precios:
-- Aplica atómicamente los precios calculados a productos y registra historial.
-- Si p_actualizar_parametros = TRUE y p_producto_ids IS NULL, persiste además
-- los parámetros globales recibidos en parametros_precio (id = 1).
-- ============================================================================
CREATE OR REPLACE FUNCTION public.fn_aplicar_precios(
  p_margen_pct NUMERIC(6, 2) DEFAULT NULL,
  p_redondeo_multiplo INT DEFAULT NULL,
  p_costo_indirecto NUMERIC(12, 2) DEFAULT NULL,
  p_producto_ids UUID[] DEFAULT NULL,
  p_actualizar_parametros BOOLEAN DEFAULT FALSE
)
RETURNS TABLE (
  productos_actualizados INT,
  historial_insertado INT,
  alertas_detectadas INT
)
LANGUAGE plpgsql
SET search_path = ''
AS $$
DECLARE
  v_actualizados INT := 0;
  v_historial INT := 0;
  v_alertas INT := 0;
BEGIN
  IF p_actualizar_parametros THEN
    IF p_producto_ids IS NOT NULL THEN
      RAISE EXCEPTION 'No se pueden actualizar parámetros globales cuando se filtra por p_producto_ids.'
        USING ERRCODE = 'invalid_parameter_value';
    END IF;

    UPDATE public.parametros_precio
    SET
      margen_ganancia_pct = COALESCE(p_margen_pct, margen_ganancia_pct),
      redondeo_multiplo = COALESCE(p_redondeo_multiplo, redondeo_multiplo),
      costo_indirecto = COALESCE(p_costo_indirecto, costo_indirecto)
    WHERE id = 1;
  END IF;

  WITH preview AS (
    SELECT *
    FROM public.fn_preview_precios(
      p_margen_pct,
      p_redondeo_multiplo,
      p_costo_indirecto,
      p_producto_ids
    )
  ),
  actualizados AS (
    UPDATE public.productos p
    SET
      costo_calculado = pv.costo_nuevo,
      costo_redondeado = pv.costo_redondeado_nuevo,
      precio_venta = pv.precio_nuevo
    FROM preview pv
    WHERE p.id = pv.producto_id
      AND pv.cambia_precio = TRUE
    RETURNING
      p.id AS producto_id,
      pv.costo_redondeado_nuevo,
      pv.precio_actual AS precio_anterior,
      pv.precio_nuevo,
      pv.margen_usado,
      pv.costo_indirecto_usado,
      pv.alerta_variacion
  ),
  ins_historial AS (
    INSERT INTO public.historial_precios (
      producto_id,
      costo_redondeado,
      precio_anterior,
      precio_nuevo,
      margen_usado,
      costo_indirecto_usado
    )
    SELECT
      a.producto_id,
      a.costo_redondeado_nuevo,
      a.precio_anterior,
      a.precio_nuevo,
      a.margen_usado,
      a.costo_indirecto_usado
    FROM actualizados a
    WHERE a.precio_anterior IS DISTINCT FROM a.precio_nuevo
    RETURNING id
  )
  SELECT
    (SELECT COUNT(*)::INT FROM actualizados),
    (SELECT COUNT(*)::INT FROM ins_historial),
    (SELECT COUNT(*)::INT FROM actualizados WHERE alerta_variacion = TRUE)
  INTO v_actualizados, v_historial, v_alertas;

  RETURN QUERY SELECT v_actualizados, v_historial, v_alertas;
END;
$$;

COMMENT ON FUNCTION public.fn_aplicar_precios(NUMERIC, INT, NUMERIC, UUID[], BOOLEAN) IS
  'Aplica en forma transaccional los nuevos costos y precios calculados por fn_preview_precios y registra cambios en historial_precios.';
