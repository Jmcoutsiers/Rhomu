# Rhomu — Tienda Editorial de Iluminación Escultórica

E-commerce de piezas de iluminación fabricadas a demanda mediante impresión 3D, compuesto por:

- **Tienda web (`src/`):** Next.js 15 (App Router), React 19, TypeScript y Tailwind CSS v4.
- **Base de datos (`database/`):** PostgreSQL (local o Supabase) con 9 tablas, motor SQL de cálculo de costos/precios y seguridad RLS.
- **App de administración (`admin-tool/`):** Aplicación de escritorio en Python + PySide6 para gestionar catálogo, insumos, precios, respaldos e imágenes WebP.

## Arranque rápido (Web)

1. Copiar `.env.example` a `.env.local` y completar variables (`DATA_SOURCE=mock` para datos locales o `DATA_SOURCE=database` con PostgreSQL).
2. Instalar dependencias y levantar el servidor:

```bash
npm install
npm run dev
```

Abrí [http://localhost:3000](http://localhost:3000).

## Scripts disponibles

- `npm run dev` — Servidor local de desarrollo.
- `npm run build` — Compilación de producción.
- `npm run start` — Servidor de producción.
- `npm run lint` — Verificación de lint.
- `npm run typecheck` — Verificación estricta de tipos TypeScript.

## App de escritorio (`admin-tool/`)

```powershell
.\admin-tool\run_admin.ps1
```

## Base de datos y Excel maestro

- **Aplicar migraciones:** `python database/scripts/aplicar_migraciones.py`
- **Exportar Excel maestro:** `python database/scripts/exportar_excel_maestro.py`
- **Importar Excel maestro (dry-run):** `.\admin-tool\.venv\Scripts\python.exe database/scripts/importar_excel_maestro.py --dry-run`
- **Pruebas SQL (seguridad RLS y motor de precios):** `python database/scripts/correr_pruebas_fase1.py`

## Documentación

- [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) — Arquitectura vigente (web, PostgreSQL y `admin-tool`).
- [docs/GUIA_EXCEL_CARGA.md](./docs/GUIA_EXCEL_CARGA.md) — Estructura de hojas y columnas de `docs/CARGA_MAESTRA_RHOMU.xlsx`.
