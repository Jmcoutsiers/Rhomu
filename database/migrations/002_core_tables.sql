-- ============================================================================
-- Migración 002: Esquema de tablas núcleo (7) y de apoyo (3) — 100% en español
-- Idempotente: utiliza IF NOT EXISTS y restricciones con nombre explícito.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. categorias (núcleo)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.categorias (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  nombre TEXT NOT NULL CHECK (btrim(nombre) <> ''),
  slug TEXT NOT NULL UNIQUE CHECK (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
  imagen_url TEXT,
  activo BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_categorias_nombre_norm
  ON public.categorias (public.fn_normalizar_texto(nombre));

-- ----------------------------------------------------------------------------
-- 2. subcategorias (núcleo) — SIN slug; UNIQUE (id, categoria_id) para FK compuesta
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.subcategorias (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  categoria_id UUID NOT NULL REFERENCES public.categorias(id) ON DELETE RESTRICT,
  nombre TEXT NOT NULL CHECK (btrim(nombre) <> ''),
  activo BOOLEAN NOT NULL DEFAULT TRUE,
  CONSTRAINT uq_subcategorias_id_categoria UNIQUE (id, categoria_id)
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_subcategorias_cat_nombre_norm
  ON public.subcategorias (categoria_id, public.fn_normalizar_texto(nombre));

CREATE INDEX IF NOT EXISTS idx_subcategorias_categoria
  ON public.subcategorias (categoria_id);

-- ----------------------------------------------------------------------------
-- 3. parametros_precio (núcleo) — fila única (id = 1)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.parametros_precio (
  id INT PRIMARY KEY DEFAULT 1 CHECK (id = 1),
  margen_ganancia_pct NUMERIC(6, 2) NOT NULL DEFAULT 100.00 CHECK (margen_ganancia_pct >= 0),
  redondeo_multiplo INT NOT NULL DEFAULT 1000 CHECK (redondeo_multiplo > 0),
  costo_indirecto NUMERIC(12, 2) NOT NULL DEFAULT 0.00 CHECK (costo_indirecto >= 0),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO public.parametros_precio (id, margen_ganancia_pct, redondeo_multiplo, costo_indirecto)
VALUES (1, 100.00, 1000, 0.00)
ON CONFLICT (id) DO NOTHING;

-- ----------------------------------------------------------------------------
-- 4. insumos (núcleo)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.insumos (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  codigo TEXT NOT NULL UNIQUE CHECK (codigo ~ '^[a-z][a-zA-Z0-9]*$'),
  nombre TEXT NOT NULL CHECK (btrim(nombre) <> ''),
  proveedor TEXT,
  precio_compra NUMERIC(12, 2) NOT NULL CHECK (precio_compra >= 0),
  cantidad_compra NUMERIC(12, 4) NOT NULL CHECK (cantidad_compra > 0),
  merma_cantidad NUMERIC(12, 4) NOT NULL DEFAULT 0 CHECK (merma_cantidad >= 0 AND merma_cantidad < cantidad_compra),
  unidad TEXT NOT NULL CHECK (unidad IN ('g', 'm', 'un', 'h')),
  activo BOOLEAN NOT NULL DEFAULT TRUE,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_insumos_nombre_norm
  ON public.insumos (public.fn_normalizar_texto(nombre));

-- ----------------------------------------------------------------------------
-- 5. productos (núcleo) — relación 1:N con categorias + subcategoria opcional
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.productos (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  codigo TEXT NOT NULL UNIQUE CHECK (codigo ~ '^[a-z][a-zA-Z0-9]*$'),
  nombre TEXT NOT NULL CHECK (btrim(nombre) <> ''),
  slug TEXT NOT NULL UNIQUE CHECK (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
  descripcion TEXT NOT NULL DEFAULT '',
  categoria_id UUID NOT NULL REFERENCES public.categorias(id) ON DELETE RESTRICT,
  subcategoria_id UUID NULL,
  stock INT NOT NULL DEFAULT 0 CHECK (stock >= 0),
  publicado BOOLEAN NOT NULL DEFAULT FALSE,
  costo_calculado NUMERIC(12, 2) CHECK (costo_calculado IS NULL OR costo_calculado >= 0),
  costo_redondeado NUMERIC(12, 2) CHECK (costo_redondeado IS NULL OR costo_redondeado >= 0),
  precio_venta NUMERIC(12, 2) CHECK (precio_venta IS NULL OR precio_venta >= 0),
  margen_override NUMERIC(6, 2) NULL CHECK (margen_override IS NULL OR margen_override >= 0),
  precio_manual NUMERIC(12, 2) NULL CHECK (precio_manual IS NULL OR precio_manual >= 0),
  archivado_en TIMESTAMPTZ NULL,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT fk_productos_subcategoria_categoria
    FOREIGN KEY (subcategoria_id, categoria_id)
    REFERENCES public.subcategorias(id, categoria_id)
    ON DELETE RESTRICT,
  CONSTRAINT chk_productos_publicado_valido
    CHECK (NOT publicado OR (archivado_en IS NULL AND precio_venta IS NOT NULL AND precio_venta > 0))
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_productos_nombre_norm_activos
  ON public.productos (public.fn_normalizar_texto(nombre))
  WHERE archivado_en IS NULL;

CREATE INDEX IF NOT EXISTS idx_productos_categoria_subcategoria
  ON public.productos (categoria_id, subcategoria_id);

CREATE INDEX IF NOT EXISTS idx_productos_publicado_activos
  ON public.productos (publicado)
  WHERE archivado_en IS NULL;

-- ----------------------------------------------------------------------------
-- 6. producto_componentes (núcleo)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.producto_componentes (
  producto_id UUID NOT NULL REFERENCES public.productos(id) ON DELETE CASCADE,
  insumo_id UUID NOT NULL REFERENCES public.insumos(id) ON DELETE RESTRICT,
  rol TEXT NOT NULL CHECK (
    rol IN (
      'cuerpo', 'base', 'floron', 'tapa', 'agarre', 'copa',
      'embalaje', 'desgaste', 'electrico', 'herraje', 'foco', 'mecanismo'
    )
  ),
  cantidad NUMERIC(12, 4) NOT NULL CHECK (cantidad >= 0),
  PRIMARY KEY (producto_id, insumo_id, rol)
);

CREATE INDEX IF NOT EXISTS idx_producto_componentes_insumo
  ON public.producto_componentes (insumo_id);

-- ----------------------------------------------------------------------------
-- 7. producto_imagenes (núcleo)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.producto_imagenes (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  producto_id UUID NOT NULL REFERENCES public.productos(id) ON DELETE CASCADE,
  url TEXT NOT NULL CHECK (btrim(url) <> ''),
  orden INT NOT NULL DEFAULT 1 CHECK (orden >= 1),
  es_portada BOOLEAN NOT NULL DEFAULT FALSE,
  hash TEXT
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_producto_imagenes_portada
  ON public.producto_imagenes (producto_id)
  WHERE es_portada = TRUE;

CREATE INDEX IF NOT EXISTS idx_producto_imagenes_producto_orden
  ON public.producto_imagenes (producto_id, orden);

-- ----------------------------------------------------------------------------
-- 8. producto_variantes (apoyo)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.producto_variantes (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  producto_id UUID NOT NULL REFERENCES public.productos(id) ON DELETE CASCADE,
  nombre TEXT NOT NULL CHECK (btrim(nombre) <> ''),
  color_hex TEXT NOT NULL CHECK (color_hex ~ '^#[0-9A-Fa-f]{6}$'),
  stock INT NOT NULL DEFAULT 0 CHECK (stock >= 0),
  precio_delta NUMERIC(12, 2) NOT NULL DEFAULT 0.00
);

CREATE INDEX IF NOT EXISTS idx_producto_variantes_producto
  ON public.producto_variantes (producto_id);

-- ----------------------------------------------------------------------------
-- 9. historial_precios (apoyo)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.historial_precios (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  producto_id UUID NOT NULL REFERENCES public.productos(id) ON DELETE CASCADE,
  costo_redondeado NUMERIC(12, 2),
  precio_anterior NUMERIC(12, 2),
  precio_nuevo NUMERIC(12, 2) NOT NULL CHECK (precio_nuevo >= 0),
  margen_usado NUMERIC(6, 2),
  costo_indirecto_usado NUMERIC(12, 2),
  fecha TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_historial_precios_producto_fecha
  ON public.historial_precios (producto_id, fecha DESC);

