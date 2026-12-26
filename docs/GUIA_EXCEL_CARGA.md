# Guía de Excel para Carga Maestra — Rhomu

> Este documento define las **hojas y columnas exactas** que debe tener `docs/CARGA_MAESTRA_RHOMU.xlsx` para importar el catálogo, costos, recetas, variantes e imágenes de forma automatizada e idempotente en PostgreSQL (tanto desde la pestaña **Respaldos e Importación** de `admin-tool` como por CLI con `database/scripts/importar_excel_maestro.py`).
>
> **Reglas generales:**
> - **No inventar datos:** si un dato opcional falta (`subcategoria_nombre`, `proveedor`, `descripcion`, `margen_override`, `precio_manual`, `imagen_url`), dejar la celda **vacía**.
> - **Producción a demanda:** el modelo de datos **no utiliza stock** (si un archivo antiguo aún trae una columna `stock`, el importador la ignora automáticamente).
> - **Precios:** no hace falta cargar costos ni precio de venta (las columnas `*_SOLO_REF` se ignoran al importar); PostgreSQL recalcula todo con el motor SQL de precios.
> - **Códigos (`codigo`):** camelCase ASCII sin espacios, sin tildes y sin `ñ` (ej. `lampara016`, `tuboRoscado`, `cajaChica`). Una vez creado un producto, su `codigo` es inmutable.
> - **Slugs (`slug`):** minúsculas con guiones sin tildes (ej. `lampara-016`, `velador-tio`).

---

## Hoja 1: `categorias`

| Columna | Obligatoria | Tipo / Regla | Ejemplo |
| :--- | :---: | :--- | :--- |
| `slug` | Sí | minúsculas con guiones, único | `iluminacion`, `decoracion` |
| `nombre` | Sí | texto visible en la web, único sin tildes/case | `Iluminación`, `Decoración` |
| `imagen_url` | No | ruta local o URL | *(vacío si no aplica)* |
| `activo` | Sí | `SI` / `NO` (default `SI`) | `SI` |

---

## Hoja 2: `subcategorias` *(opcional)*

| Columna | Obligatoria | Tipo / Regla | Ejemplo |
| :--- | :---: | :--- | :--- |
| `categoria_slug` | Sí | debe existir en hoja `categorias` | `iluminacion` |
| `nombre` | Sí | nombre visible (sin slug), único dentro de la categoría | `Colgantes`, `Veladores`, `De pie` |
| `activo` | Sí | `SI` / `NO` (default `SI`) | `SI` |

---

## Hoja 3: `parametros_precio` *(1 sola fila)*

| Columna | Obligatoria | Tipo / Regla | Ejemplo |
| :--- | :---: | :--- | :--- |
| `margen_ganancia_pct` | Sí | porcentaje >= 0 | `100` |
| `redondeo_multiplo` | Sí | entero > 0 | `1000` |
| `costo_indirecto` | Sí | pesos >= 0 (se suma por fuera del margen) | `0` |

---

## Hoja 4: `insumos`

| Columna | Obligatoria | Tipo / Regla | Ejemplo |
| :--- | :---: | :--- | :--- |
| `codigo` | Sí | camelCase ASCII único | `filamentoEcofila`, `cajaChica`, `cajaGrande`, `tuboRoscado` |
| `nombre` | Sí | nombre descriptivo único | `Filamento Ecofila recarga`, `Caja Chica`, `Caja Grande` |
| `proveedor` | No | texto | `Aguilera`, `Tolca`, *(vacío)* |
| `precio_compra` | Sí | número >= 0 (punto o coma decimal) | `16900`, `2000`, `3000`, `2539.43` |
| `cantidad_compra` | Sí | número > 0 | `1000`, `1`, `100` |
| `merma_cantidad` | Sí | número >= 0 y `< cantidad_compra` | `100` (filamentos), `0` (resto) |
| `unidad` | Sí | solo: `g`, `m`, `un`, `h` | `g`, `h`, `un`, `m` |
| `activo` | Sí | `SI` / `NO` (default `SI`) | `SI` |

---

## Hoja 5: `productos` *(1 fila por modelo)*

| Columna | Obligatoria | Tipo / Regla | Ejemplo |
| :--- | :---: | :--- | :--- |
| `codigo` | Sí | camelCase ASCII único e inmutable (matchea carpeta de fotos en Drive) | `lampara016`, `veladorTio` |
| `nombre` | Sí | nombre comercial visible en la web (único entre no archivados) | `Lámpara Cumulus`, `Velador Tio` |
| `slug` | Sí | URL amigable única (`minúsculas-con-guiones`) | `lampara-cumulus`, `velador-tio` |
| `descripcion` | No | descripción comercial y detalles técnicos/medidas | `Medidas: 28 x 28 x 24 cm` |
| `categoria_slug` | Sí | debe existir en hoja `categorias` | `iluminacion` |
| `subcategoria_nombre` | No | si se completa, debe existir para esa categoría en `subcategorias` | `Colgantes` o *(vacío)* |
| `publicado` | Sí | `SI` / `NO` (requiere precio > 0 y una imagen de portada) | `SI` / `NO` |
| `margen_override` | No | % puntual si el modelo lleva margen distinto al general | *(vacío)* o `120` |
| `precio_manual` | No | precio fijo en pesos si se desea pisar el cálculo automático | *(vacío)* o `35000` |

---

## Hoja 6: `producto_componentes` *(receta de costos — 1 fila por insumo del modelo)*

| Columna | Obligatoria | Tipo / Regla | Ejemplo |
| :--- | :---: | :--- | :--- |
| `producto_codigo` | Sí | debe existir en hoja `productos` | `lampara016` |
| `insumo_codigo` | Sí | debe existir en hoja `insumos` | `filamentoEcofila`, `horaMaquina`, `cajaChica`, `cajaGrande`, `portalampara`, `cable`, `tuboRoscado`, `tuerca`, `tecla`, `enchufe` |
| `rol` | Sí | solo: `cuerpo`, `base`, `floron`, `tapa`, `agarre`, `copa`, `embalaje`, `desgaste`, `electrico`, `herraje`, `foco`, `mecanismo` | `cuerpo`, `embalaje`, `desgaste`, `electrico` |
| `cantidad` | Sí | número >= 0 en la unidad del insumo (`g`, `h`, `m`, `un`) | `403`, `5`, `1`, `0.6`, `0.12` |

---

## Hoja 7: `producto_variantes` *(opcional — selector de colores en la web)*

| Columna | Obligatoria | Tipo / Regla | Ejemplo |
| :--- | :---: | :--- | :--- |
| `producto_codigo` | Sí | debe existir en hoja `productos` | `lampara016` |
| `nombre` | Sí | nombre del color / acabado | `Blanco cálido`, `Arena`, `Terracota`, `Negro mate` |
| `color_hex` | Sí | código HEX de 6 dígitos con `#` | `#F5F0E6`, `#D8C8B4`, `#B56345`, `#1E1E1E` |
| `precio_delta` | No | recargo/descuento en pesos (default `0`) | `0` |

---

## Hoja 8: `producto_imagenes` *(opcional — también se cargan desde Drive en `admin-tool`)*

| Columna | Obligatoria | Tipo / Regla | Ejemplo |
| :--- | :---: | :--- | :--- |
| `producto_codigo` | Sí | debe existir en hoja `productos` | `lampara016` |
| `url` | Sí | ruta local o URL WebP | `/images/products/lampara016/lampara016_01.webp` |
| `orden` | Sí | entero >= 1 (`1`, `2`, `3`...) | `1` |
| `es_portada` | Sí | `SI` / `NO` (**máximo un `SI` por producto**) | `SI` |

> **Nota:** `historial_precios` no se carga por Excel; PostgreSQL la completa automáticamente al recalcular precios.
