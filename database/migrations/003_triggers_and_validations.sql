-- ============================================================================
-- Migración 003: Triggers de integridad y reglas de negocio
-- Idempotente: reemplaza funciones y recrea triggers de forma segura.
-- ============================================================================

-- Validación de reglas de productos:
-- 1) codigo es inmutable una vez creado.
-- 2) No se permite publicado = TRUE si el producto está archivado o sin precio_venta > 0.
-- 3) Actualiza updated_at en cada UPDATE.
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
  END IF;

  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_productos_validar ON public.productos;
CREATE TRIGGER trg_productos_validar
  BEFORE INSERT OR UPDATE ON public.productos
  FOR EACH ROW
  EXECUTE FUNCTION public.fn_validar_producto();

DROP TRIGGER IF EXISTS trg_insumos_updated_at ON public.insumos;
CREATE TRIGGER trg_insumos_updated_at
  BEFORE UPDATE ON public.insumos
  FOR EACH ROW
  EXECUTE FUNCTION public.fn_set_updated_at();

DROP TRIGGER IF EXISTS trg_parametros_precio_updated_at ON public.parametros_precio;
CREATE TRIGGER trg_parametros_precio_updated_at
  BEFORE UPDATE ON public.parametros_precio
  FOR EACH ROW
  EXECUTE FUNCTION public.fn_set_updated_at();
