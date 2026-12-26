-- ============================================================================
-- Migración 008: Bloqueo de publicación sin imagen de portada (FASE 5)
-- Idempotente: reemplaza funciones y recrea triggers de forma segura.
-- Reglas:
--   1) No se permite publicado = TRUE en productos si no existe al menos una
--      fila en producto_imagenes con es_portada = TRUE para ese producto.
--   2) Si un producto está publicado = TRUE, no se puede terminar una
--      transacción dejándolo sin portada (trigger diferido que permite
--      intercambiar portadas dentro de la misma transacción).
-- ============================================================================

CREATE OR REPLACE FUNCTION public.fn_validar_producto()
RETURNS TRIGGER
LANGUAGE plpgsql
SET search_path = ''
AS $$
BEGIN
  IF TG_OP = 'UPDATE' THEN
    IF NEW.codigo IS DISTINCT FROM OLD.codigo THEN
      RAISE EXCEPTION 'El código del producto (%) es inmutable y no puede modificarse.', OLD.codigo
        USING ERRCODE = 'check_violation';
    END IF;
    NEW.updated_at := NOW();
  END IF;

  IF NEW.publicado THEN
    IF NEW.archivado_en IS NOT NULL THEN
      RAISE EXCEPTION 'No se puede publicar el producto (%) porque está archivado.', NEW.codigo
        USING ERRCODE = 'check_violation';
    END IF;

    IF NEW.precio_venta IS NULL OR NEW.precio_venta <= 0 THEN
      RAISE EXCEPTION 'No se puede publicar el producto (%) sin un precio_venta mayor a 0.', NEW.codigo
        USING ERRCODE = 'check_violation';
    END IF;

    IF NOT EXISTS (
      SELECT 1
      FROM public.producto_imagenes pi
      WHERE pi.producto_id = NEW.id
        AND pi.es_portada = TRUE
    ) THEN
      RAISE EXCEPTION 'No se puede publicar el producto (%) sin una imagen de portada.', NEW.codigo
        USING ERRCODE = 'check_violation';
    END IF;
  END IF;

  RETURN NEW;
END;
$$;

CREATE OR REPLACE FUNCTION public.fn_validar_portada_producto_publicado()
RETURNS TRIGGER
LANGUAGE plpgsql
SET search_path = ''
AS $$
DECLARE
  v_prod_codigo TEXT;
BEGIN
  -- Solo aplica si se borró o se desmarcó una portada
  IF TG_OP = 'DELETE' AND NOT OLD.es_portada THEN
    RETURN NULL;
  END IF;
  IF TG_OP = 'UPDATE' AND (NOT OLD.es_portada OR NEW.es_portada) THEN
    RETURN NULL;
  END IF;

  SELECT p.codigo
  INTO v_prod_codigo
  FROM public.productos p
  WHERE p.id = OLD.producto_id
    AND p.publicado = TRUE;

  IF FOUND THEN
    IF NOT EXISTS (
      SELECT 1
      FROM public.producto_imagenes pi
      WHERE pi.producto_id = OLD.producto_id
        AND pi.es_portada = TRUE
    ) THEN
      RAISE EXCEPTION 'El producto publicado (%) no puede quedar sin imagen de portada. Despublicalo primero o asigná otra portada.', v_prod_codigo
        USING ERRCODE = 'check_violation';
    END IF;
  END IF;

  RETURN NULL;
END;
$$;

DROP TRIGGER IF EXISTS trg_producto_imagenes_portada_publicado ON public.producto_imagenes;
CREATE CONSTRAINT TRIGGER trg_producto_imagenes_portada_publicado
  AFTER UPDATE OR DELETE ON public.producto_imagenes
  DEFERRABLE INITIALLY DEFERRED
  FOR EACH ROW
  EXECUTE FUNCTION public.fn_validar_portada_producto_publicado();

REVOKE ALL ON FUNCTION public.fn_validar_portada_producto_publicado() FROM PUBLIC, web_app, admin_app;
