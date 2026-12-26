-- ============================================================================
-- Migración 007: Eliminación de consultas_contacto (consultas 100% vía WhatsApp)
-- Idempotente. Aprobada explícitamente por el cliente.
-- ============================================================================

DROP TABLE IF EXISTS public.consultas_contacto;
