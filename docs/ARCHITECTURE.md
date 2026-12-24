# Arquitectura e Infraestructura — Tienda Editorial de Iluminación

Este documento mapea la arquitectura inicial, la estructura de ficheros y la hoja de ruta de escalado para evolucionar desde el MVP actual hacia una tienda completa conectada a base de datos y medios de pago sin reescribir el frontend.

---

## 1. Stack Seleccionado y Por Qué

| Capa | Tecnología | Motivo |
| :--- | :--- | :--- |
| **Framework Full-Stack** | Next.js 15 (App Router) + React 19 + TypeScript | Unifica frontend SEO-friendly (Server Components) y API Backend (`/api/*`) en un solo repositorio mantenible. |
| **Estilos** | Tailwind CSS v4 + Design Tokens (`globals.css`) | Estética editorial fiel a la referencia, cero CSS muerto y fácil ajuste de paleta/tipografía desde tokens centrales. |
| **Capa de Datos (Hoy)** | Patrón Repository (`IProductRepository`) + Seed tipado (`src/data/`) | Desacopla 100% la UI del origen de datos. |
| **Base de Datos (Fase 2)** | PostgreSQL (Supabase o Neon) + Schema listo (`database/schema.sql`) | Relacional, escalable, gratuito en etapa inicial y compatible con Prisma o Drizzle ORM. |
| **Media / Imágenes** | `public/images/*` (Fase 1) → Supabase Storage / Cloudinary (Fase 2) | `next.config.ts` ya habilita dominios externos y optimización automática de Next Image. |
| **Hosting Recomendado** | Vercel (Hobby/Pro) o Docker/Node | Deploy automático desde Git, SSL gratis, CDN global y variables de entorno gestionadas. |

---

## 2. Estructura de Ficheros

```text
Pagina Mateo/
├── database/
│   └── schema.sql                       # Modelo relacional completo (PostgreSQL / Supabase)
├── docs/
│   └── ARCHITECTURE.md                  # Este mapeo técnico
├── public/
│   └── images/
│       ├── hero/                        # Imagen principal del Hero
│       ├── categories/                  # 4 fotos cuadradas de categorías
│       └── products/                    # Fotos de catálogo (1 archivo por producto)
└── src/
    ├── config/
    │   └── site.ts                      # Marca, redes, WhatsApp, envío gratis y navegación
    ├── types/                           # Contratos TypeScript compartidos (Product, Cart, Forms)
    ├── data/                            # Seed inicial (categorías y 8 productos de ejemplo)
    ├── lib/
    │   ├── format.ts                    # Formato ARS ($50.000,00) y links de WhatsApp
    │   └── repositories/
    │       ├── product.repository.ts    # Interfaz IProductRepository + Factory (mock | database)
    │       ├── mock-product.repository.ts
    │       ├── db-product.repository.ts # Adaptador listo para conectar PostgreSQL
    │       └── lead.repository.ts       # Persistencia de newsletter y consultas
    ├── context/
    │   └── cart-context.tsx             # Carrito global persistente en localStorage
    ├── components/
    │   ├── layout/                      # AnnouncementBar, Header, BrandLogo, Footer, CartDrawer, SearchModal, WhatsAppButton
    │   ├── home/                        # Hero, CategoryGrid, CustomDesignBanner, CollectionBanner, FeaturedProducts, TrustBadges, Newsletter
    │   ├── products/                    # ProductCard, ProductCatalogClient, ProductDetailClient
    │   └── contact/                     # ContactForm
    └── app/
        ├── page.tsx                     # Home
        ├── productos/page.tsx           # Catálogo con filtros y búsqueda
        ├── productos/[slug]/page.tsx    # Ficha técnica y compra de cada pieza
        ├── contacto/page.tsx            # Diseño personalizado y taller
        └── api/                         # Endpoints REST listos para BD (/products, /newsletter, /contact)
```

---

## 3. Cómo Conectar la Base de Datos (Fase 2) sin Romper Nada

Toda lectura de catálogo pasa por `getProductRepository()` (`src/lib/repositories/product.repository.ts`). Ningún componente importa directamente datos crudos ni queries SQL.

### Pasos de migración a PostgreSQL / Supabase:
1. **Crear BD** en [Supabase](https://supabase.com) o [Neon](https://neon.tech) (plan gratuito sobra para iniciar).
2. **Ejecutar** `database/schema.sql` en el SQL Editor para crear las tablas:
   - `categories`
   - `products`
   - `product_categories`
   - `product_variants`
   - `newsletter_subscribers`
   - `custom_inquiries`
   - `orders` + `order_items` (listo para Fase 3)
3. **Instalar cliente/ORM** (recomendado: `@supabase/supabase-js` o `drizzle-orm` + `postgres`).
4. **Completar los 5 métodos** de `src/lib/repositories/db-product.repository.ts` y conectar `src/lib/repositories/lead.repository.ts`.
5. **Configurar `.env.local`** tomando `.env.example`:
   ```env
   DATA_SOURCE=database
   DATABASE_URL="postgresql://..."
   ```

---

## 4. Hoja de Ruta de Escalado Sugerida

### Fase 1 — Actual (Implementada)
- Estética editorial fiel al diseño de referencia (Home + Catálogo + Detalle + Contacto/Personalizado).
- Carrito interactivo con cálculo de envío gratis y cierre de pedido por WhatsApp.
- Buscador en vivo vía `/api/products`, Newsletter vía `/api/newsletter` y Consultas vía `/api/contact`.
- Imágenes de ejemplo desacopladas en `public/images/` fáciles de sustituir.

### Fase 2 — Base de Datos + Panel de Administración Simple
- Conectar `DbProductRepository` a Supabase/PostgreSQL.
- Subir fotos reales a Supabase Storage / Cloudinary.
- Agregar ruta protegida `/admin` (con Supabase Auth o NextAuth) para crear/editar productos, actualizar precios y stock (`¡Última unidad!` se activa automáticamente cuando `stock === 1`) y ver suscriptores/consultas.

### Fase 3 — Checkout Online & Logística
- Integrar **Mercado Pago Checkout Pro** (preferencia de pago desde `/api/checkout` + webhook para actualizar `orders.payment_status` y descontar stock).
- Integrar cotizador de envíos (Correo Argentino / Andreani / Envia.com).
- Correos transaccionales (Resend) para confirmación de compra y bienvenida al newsletter.

---

## 5. Mantenimiento Rápido del Día a Día

- **Cambiar nombre de marca, WhatsApp, email, redes o monto de envío gratis:** editar únicamente `src/config/site.ts`.
- **Reemplazar imágenes de ejemplo por fotos reales:** sobreescribir los `.jpg` en `public/images/hero/`, `public/images/categories/` y `public/images/products/` manteniendo el nombre, o cambiar la ruta/URL en `src/data/products.ts` (o en la BD en Fase 2).
- **Cambiar precios, stock o agregar productos (antes de BD):** editar `src/data/products.ts`.
