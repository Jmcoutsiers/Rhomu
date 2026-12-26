-- ============================================================================
-- Migración 001: Extensiones y utilidades base (PostgreSQL 18 / Supabase)
-- Idempotente: segura para ejecutar múltiples veces.
-- ============================================================================

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_namespace WHERE nspname = 'extensions') THEN
    CREATE EXTENSION IF NOT EXISTS pgcrypto WITH SCHEMA extensions;
    CREATE EXTENSION IF NOT EXISTS unaccent WITH SCHEMA extensions;
  ELSE
    CREATE EXTENSION IF NOT EXISTS pgcrypto;
    CREATE EXTENSION IF NOT EXISTS unaccent;
  END IF;
END
$$;

-- Wrapper IMMUTABLE sobre unaccent() para permitir índices funcionales únicos.
-- Compatible tanto con PostgreSQL local (extensión en public) como con Supabase
-- (donde unaccent suele instalarse en el esquema extensions).
-- Fija SET search_path = '' para cumplir con Supabase Security Advisor.
DO $$
DECLARE
  v_unaccent_schema TEXT;
BEGIN
  SELECT n.nspname
  INTO v_unaccent_schema
  FROM pg_extension e
  JOIN pg_namespace n ON n.oid = e.extnamespace
  WHERE e.extname = 'unaccent';

  IF v_unaccent_schema IS NULL THEN
    RAISE EXCEPTION 'La extensión unaccent no está instalada.';
  END IF;

  EXECUTE format(
    $fn$
      CREATE OR REPLACE FUNCTION public.fn_normalizar_texto(p_texto TEXT)
      RETURNS TEXT
      LANGUAGE sql
      IMMUTABLE
      PARALLEL SAFE
      STRICT
      SET search_path = ''
      AS $body$
        SELECT lower(btrim(%1$I.unaccent('%1$I.unaccent'::regdictionary, p_texto)));
      $body$;
    $fn$,
    v_unaccent_schema
  );
END
$$;

COMMENT ON FUNCTION public.fn_normalizar_texto(TEXT) IS
  'Normaliza texto (trim, minúsculas y sin tildes) para unicidad insensible a mayúsculas/acentos.';

-- Trigger genérico para actualizar updated_at en cada UPDATE.
CREATE OR REPLACE FUNCTION public.fn_set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
SET search_path = ''
AS $$
BEGIN
  NEW.updated_at := NOW();
  RETURN NEW;
END;
$$;
