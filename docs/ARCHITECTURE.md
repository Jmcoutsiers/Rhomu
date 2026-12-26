# Arquitectura del Sistema — Rhomu

Documento técnico de referencia sobre el estado real del proyecto: tienda web, base de datos PostgreSQL y herramienta de administración de escritorio.

---

## 1. Visión General y Stack

| Componente | Tecnología | Responsabilidad |
| :--- | :--- | :--- |
| **Storefront Web (`src/`)** | Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS v4 | Catálogo público, ficha con galería/lightbox y variantes, carrito persistente en `localStorage` con cierre por WhatsApp, y contacto directo por WhatsApp. |
| **Acceso a Datos Web** | `postgres` (`postgres.js`) + Patrón Repository (`IProductRepository`) | Lectura exclusiva desde el servidor vía vistas públicas con rol `web_app` (solo lectura) y caché por tag (`catalogo`). Mantiene `DATA_SOURCE=mock` como rollback inmediato. |
| **Base de Datos (`database/`)** | PostgreSQL 18 (local) / Supabase (producción) | 9 tablas en español con `ENABLE + FORCE ROW LEVEL SECURITY`, motor SQL exclusivo de cálculo de costos/precios y 5 vistas públicas (`security_invoker=true, security_barrier=true`). |
| **App de Administración (`admin-tool/`)** | Python 3.14, PySide6, `psycopg` v3, `keyring`, Pillow, `openpyxl` | ABM de productos, recetas, variantes, insumos y categorías; simulación/aplicación de precios; sincronización Drive → WebP; respaldos JSON+CSV e importación del Excel maestro. Se conecta como rol `admin_app`. |
| **Hosting y Cron** | Vercel + `vercel.json` | Despliegue web, revalidación on-demand (`/api/revalidate`) y cron diario keep-alive (`/api/cron/keep-alive`). |

---

## 2. Estructura del Repositorio

```text
Rhomu/
├── admin-tool/                          # App de escritorio (Python + PySide6)
│   ├── main.py                          # Punto de entrada
│   ├── run_admin.ps1                    # Lanzador local con .venv
│   ├── requirements.txt
│   ├── app/
│   │   ├── config.py                    # Settings locales + Windows Credential Manager (keyring)
│   │   ├── db.py                        # Cliente psycopg v3 (rol admin_app)
│   │   ├── backups.py                   # Respaldos completos JSON + CSV (retención 30)
│   │   ├── normalizer.py                # Normalización de nombres, siglas, código y slug
│   │   ├── revalidate.py                # Dispara POST /api/revalidate en la web
│   │   ├── images/                      # Escaneo Drive solo lectura, WebP/EXIF y storage
│   │   └── ui/                          # Ventana principal y 6 pestañas
│   └── tests/
│       └── test_unit_core.py            # Pruebas unitarias puras (sin BD ni UI)
├── database/
│   ├── migrations/                      # 001..009 migraciones SQL idempotentes
│   ├── scripts/
│   │   ├── aplicar_migraciones.py       # Aplica 001..009 sobre PostgreSQL
│   │   ├── exportar_excel_maestro.py    # Genera docs/CARGA_MAESTRA_RHOMU.xlsx desde BD
│   │   ├── importar_excel_maestro.py    # Importador validado/idempotente (usado también por admin-tool)
│   │   ├── correr_pruebas_fase1.py      # Ejecutor de pruebas SQL
│   │   └── pg_local.ps1                 # Start/stop/status de PostgreSQL local
│   └── tests/
│       └── test_fase1.sql               # Batería SQL (en ROLLBACK): RLS, roles, triggers y precios
├── docs/
│   ├── ARCHITECTURE.md                  # Este documento
│   ├── GUIA_EXCEL_CARGA.md              # Referencia de columnas del Excel maestro
│   └── CARGA_MAESTRA_RHOMU.xlsx         # Planilla maestra de carga masiva
├── public/images/
│   ├── brand/                           # Logo de marca
│   ├── hero/                            # Foto principal del Hero
│   ├── categories/                      # 4 fotos editoriales de Home y taller
│   └── products/                        # Carpetas <codigo>/*.webp (+ .jpg de respaldo mock)
├── src/
│   ├── app/
│   │   ├── page.tsx                     # Home
│   │   ├── productos/page.tsx           # Catálogo con filtros por categoría/subcategoría/búsqueda
│   │   ├── productos/[slug]/page.tsx    # Ficha de pieza + lightbox + relacionados
│   │   ├── contacto/page.tsx            # Diseño personalizado (envío directo a WhatsApp)
│   │   └── api/
│   │       ├── products/route.ts        # GET catálogo (usado por SearchModal)
│   │       ├── products/[slug]/route.ts # GET producto puntual
│   │       ├── revalidate/route.ts      # POST invalidación caché (Bearer REVALIDATE_SECRET)
│   │       └── cron/keep-alive/route.ts # GET ping diario a BD (Bearer CRON_SECRET)
│   ├── components/                      # home/, layout/, products/
│   ├── config/site.ts                   # Marca, envíos, cuotas, WhatsApp y redes
│   ├── context/cart-context.tsx         # Carrito global persistente en localStorage
│   ├── data/                            # Categorías editoriales de Home + catálogo fallback mock
│   ├── lib/
│   │   ├── db.ts                        # Singleton postgres.js (compatible Supavisor 6543)
│   │   ├── format.ts                    # Formato ARS y armado de links WhatsApp
│   │   └── repositories/                # IProductRepository + DbProductRepository + MockProductRepository
│   └── types/                           # Contratos TypeScript (product.ts, cart.ts)
├── .env.example                         # Plantilla de variables sin secretos
└── vercel.json                          # Configuración de Cron diario keep-alive
```

---

## 3. Modelo de Datos y Reglas de Negocio

Producción **100% a demanda** (sin gestión de stock, eliminada en la migración `009_remove_stock.sql`). Consultas y pedidos se canalizan por **WhatsApp** (sin tabla de newsletter ni de contacto en BD).

### Tablas (9 en total, todas con `ENABLE + FORCE ROW LEVEL SECURITY`)
1. `categorias` (`id`, `nombre`, `slug`, `imagen_url`, `activo`)
2. `subcategorias` (`id`, `categoria_id`, `nombre`, `activo` — relación 1:N, sin `slug`)
3. `parametros_precio` (fila única `id = 1`: `margen_ganancia_pct`, `redondeo_multiplo`, `costo_indirecto`)
4. `insumos` (`codigo` camelCase ASCII, `precio_compra`, `cantidad_compra`, `merma_cantidad`, `unidad`)
5. `productos` (`codigo` inmutable, `nombre`, `slug`, `descripcion`, `categoria_id`, `subcategoria_id`, `publicado`, `costo_calculado`, `costo_redondeado`, `precio_venta`, `margen_override`, `precio_manual`, `archivado_en`)
6. `producto_componentes` (receta de insumos por producto y `rol`)
7. `producto_imagenes` (`url`, `orden`, `es_portada` único por producto, `hash` SHA-256 anti-duplicados)
8. `producto_variantes` (`nombre`, `color_hex`, `precio_delta`)
9. `historial_precios` (auditoría automática al aplicar precios)

### Reglas críticas garantizadas en PostgreSQL
- **Motor exclusivo de precios en SQL (`NUMERIC`):** `fn_preview_precios()` y `fn_aplicar_precios()` aplican merma (`precio_compra / (cantidad_compra - merma_cantidad)`), redondeo hacia arriba por múltiplo (`1000`), margen general u override, `costo_indirecto` fuera del margen, `precio_manual` y alerta por variación `> 30%`.
- **Bloqueo de publicación segura:** un producto no puede quedar `publicado = TRUE` si está archivado, no tiene `precio_venta > 0` o no tiene una imagen marcada como `es_portada = TRUE`.
- **Aislamiento de roles:** `web_app` solo tiene `SELECT` sobre las 5 vistas públicas (`vw_*_publicas`) y nunca puede acceder a costos, márgenes, insumos ni funciones de cálculo. `admin_app` opera el ABM y el motor de precios.

---

## 4. Mantenimiento Habitual

- **Marca, WhatsApp, cuotas, redes o envío gratis:** editar `src/config/site.ts` (o variables `NEXT_PUBLIC_*` en `.env.local` / Vercel).
- **Catálogo, insumos, precios e imágenes:** gestionar desde `admin-tool` y presionar **"Publicar cambios en la web"** para invalidar el caché vía `/api/revalidate`.
- **Rollback de emergencia:** cambiar `DATA_SOURCE=mock` en las variables de entorno para servir el catálogo local de `src/data/` sin depender de la base de datos.
