# Auditoría UI/UX & QA — Rhomu (`rhomu.vercel.app`)

Resumen ejecutivo y checklist de prueba tras auditoría en **Chrome real** (Desktop `1440×900` y Mobile `390×844`, Modo Claro y Modo Oscuro) + revisión de código, Supabase y activos fotográficos.

> *Se omite `es_estreno` / `es_popular` vacíos porque están en definición.*

---

## Verificación de Redes Sociales (Estado actual)

- **WhatsApp en producción:** ✅ número real activo (`5493512575919`, Córdoba) en botón flotante, Detalle, Carrito, `TrustBadges` y `/contacto`. *(Nota: en `.env.local` no está cargado y cae en `5491100000000` al correr local).*
- **Instagram, TikTok y Pinterest:** ✅ íconos SVG nítidos, buena alineación y contraste en claro y oscuro (Desktop y Mobile) en `TrustBadges`, `Footer` y `/contacto`.
- **Pendientes menores en redes:**
  - [x] Limpiar parámetro de tracking `?lqvp=...` en la URL de Instagram (`src/config/site.ts`) — handle `@rhomudesing` confirmado.
  - [x] En Mobile (`390px`), el botón flotante de WhatsApp pisa el final del texto de copyright en el Footer → agregado `pt-5 pb-20 sm:py-5` al pie del Footer.
  - [x] Sumar ícono de WhatsApp al botón `"Finalizar pedido por WhatsApp"` en `CartDrawer` para consistencia con el resto del sitio.

---

## 1. Bugs Críticos (arreglar primero)

- [x] **JS `SyntaxError` en `<head>` en TODAS las páginas + flash blanco en Modo Oscuro**
  - **Causa:** `src/app/layout.tsx` importa `THEME_STORAGE_KEY` desde un archivo `'use client'` (`theme-context.tsx`). Next.js serializa un proxy con comilla simple y rompe el `<script>` inline.
  - **Cómo probar:** abrir DevTools → Consola en `https://rhomu.vercel.app` (aparece `Uncaught SyntaxError: missing ) after argument list`). Activar Modo Oscuro y recargar `F5`: se ve un destello blanco antes de pintar `#111111`.
  - **Fix:** mover `THEME_STORAGE_KEY` a un módulo compartido sin `'use client'` (o literal `'rhomu-theme'`).

- [x] **`:hover` pegado en Mobile en la galería de producto**
  - **Causa:** `.group:hover .theme-swap-*` en `globals.css` no está restringido a `@media (hover: hover) and (pointer: fine)`.
  - **Cómo probar:** en Mobile (`390px`) en Modo Oscuro, entrar a `/productos/lampara-patron` y tocar la flecha `>` → la foto queda clavada con fondo blanco hasta tocar afuera.
  - **Fix:** envolver el swap por hover en `@media (hover: hover) and (pointer: fine)` + agregar un botón discreto en Detalle para alternar vista encendida/apagada en táctil.

---

## 2. Fallas en Cambio de Fotos por Modo y Crossfade

- [x] **Hover sobre texto o botón dispara el swap + zoom en `ProductCard`**
  - **Cómo probar:** pasar el mouse solo por el nombre o por `"Agregar al carrito"` sin tocar la foto → la imagen cambia de modo igual.
  - **Fix:** limitar `group` solo al `<Link>` de la foto (`ProductCard.tsx`).

- [x] **Hover sobre flechas `<`/`>` o `"Ampliar"` dispara el swap en Detalle**
  - **Cómo probar:** en `/productos/lampara-patron`, acercar el mouse a `>` en Modo Oscuro → la foto salta a blanco justo antes de cambiar.
  - **Fix:** aislar el contenedor del hover o reemplazar en Detalle por un toggle explícito *"Ver encendida / Ver apagada"*.

- [x] **Bache de opacidad (~25% transparentado) en el punto medio del crossfade**
  - **Causa:** `theme-swap-light` y `theme-swap-dark` animan opacidad en simultáneo (`1→0` y `0→1`) con `transition-all`.
  - **Cómo probar:** hacer hover lento en cualquier card sobre fondo oscuro/claro: en el medio se trasluce levemente el fondo.
  - **Fix:** dejar la capa base en `opacity: 1` fija y animar solo la capa superior (`0 ↔ 1`) usando `transition-[opacity,transform]`.

- [x] **Lightbox (`Ampliar`) abre la foto opuesta a la que se ve durante el hover**
  - **Cómo probar:** en Modo Claro, hacer hover en la foto principal (se ve encendida `_dark`) y hacer clic para ampliar → abre la foto clara apagada. *(Extra: traducir controles del Lightbox de inglés a español).*
  - **Fix:** sincronizar `slides` / estado activo al abrir el Lightbox.

- [x] **Miniaturas del Carrito (`CartDrawer`) no usan `_dark` en Modo Oscuro**
  - **Cómo probar:** en Modo Oscuro, agregar 1–2 productos y abrir el carrito → salen recuadros con fondo blanco brillante (a diferencia de `SearchModal`, que sí cambia a `_dark`).
  - **Fix:** guardar también `darkImage` en `CartItem` y renderizar `theme-only-light` / `theme-only-dark`.

- [ ] **Saltos de encuadre/cable en 3 pares de fotos (requiere ajustar/re-exportar activos)**
  - **Cómo probar:** hacer hover sobre **`Velador Pilar`**, **`Velador Bucket`** y **`Velador Tricub`**.
  - **Detalle:** en Pilar y Bucket el cable salta de derecha ↔ izquierda y cambia el tamaño; en Tricub cambia escala/posición y aparece el cable solo en claro. *(Ya se limpiaron los 2 archivos duplicados huérfanos en `public/images/products/`: `veladorBucket_02.webp` y `veladorTricub_02.webp`).*

---

## 3. Bugs Funcionales UX

- [x] **Banner superior de `/productos` desincronizado con filtros cliente**
  - **Cómo probar:** entrar a `/productos?coleccion=estrenos` (título `"Estrenos"`) y tocar `"Todos"` → muestra las 29 piezas pero el `<h1>` sigue diciendo `"Estrenos"`.
  - **Fix:** derivar el título/subtítulo del banner desde el estado activo del cliente (o actualizar el heading en `ProductCatalogClient`).

- [x] **Anclas `/contacto#personalizado` y `/contacto#taller` tapadas por el Header sticky**
  - **Cómo probar:** entrar desde Home a `"Diseño personalizado"` o `"Nuestro taller"` → el header (`~130px`) corta el título y la foto.
  - **Fix:** agregar `scroll-mt-36` a `#personalizado` y `#taller` en `src/app/contacto/page.tsx`.

- [x] **Miniaturas de `Lampara Patron` no sincronizan la variante de color**
  - **Cómo probar:** en `/productos/lampara-patron`, tocar la miniatura #2 (*Hueso*) y tocar `"Agregar al carrito"` → agrega *Arena pastel* por error.
  - **Fix:** sincronizar `selectedVariantId` al cambiar de foto cuando corresponda (y no depender de `variants.length === images.length`).

- [x] **Doble botón `× ×` en `SearchModal`**
  - **Cómo probar:** abrir la lupa y escribir `"cumulus"` → aparece la `×` nativa del `<input type="search">` pegada a la `×` del modal.
  - **Fix:** usar `type="text"` o ocultar `::-webkit-search-cancel-button`.

- [x] **Selector de color clickeable cuando hay 1 sola variante (28/29 productos)**
  - **Cómo probar:** entrar a cualquier producto salvo `Lampara Patron` → muestra un botón de color que no hace nada al tocarlo.
  - **Fix:** renderizar como dato informativo no clickeable cuando `variants.length === 1`.

---

## 4. Mejoras Estéticas (Modo Claro, Modo Oscuro y Productos)

- [x] **Curaduría de las 8 "Piezas destacadas" en Home (`src/app/page.tsx`)**
  - **Cómo probar:** mirar la grilla de Home debajo de *"Luz escultórica"* → hoy 4 de 8 son decoración ($4k–$6k, incl. organizador de maquillaje) y no sale ningún velador ni Cumulus 1/2/3.
  - **Fix:** priorizar iluminación icónica (veladores + colgantes) o definir criterio explícito de destacados.

- [x] **Botón `"Agregar al carrito"` en `ProductCard` (Modo Oscuro)**
  - **Cómo probar:** ver `/productos` en Modo Oscuro → los 29 botones crema sólidos compiten visualmente contra las lámparas encendidas.
  - **Fix:** bajar peso visual en cards (estilo *outline* fino o superficie oscura con borde que se ilumina en hover).

- [x] **Marco sutil en fotos de productos (`ProductCard`)**
  - **Cómo probar:** en claro y oscuro, los bordes de varias fotos se funden con el fondo de la página o marcan rectángulos disparejos.
  - **Fix:** agregar `ring-1 ring-black/[0.05] dark:ring-white/[0.07]` en el contenedor de imagen.

- [x] **Limpieza y valor informativo en `ProductCard`**
  - Quitar `,00` innecesario en precios enteros (`$30.000` en vez de `$30.000,00`).
  - Mostrar bolitas de color (*swatches*) si el producto tiene >1 variante (`Lampara Patron`).
  - Micro-etiqueta discreta de subcategoría (`Velador`, `Colgante`, etc.). *(Queda pendiente solo corregir tildes en nombres cargados en Supabase, ej. `Lámpara`, desde el admin-tool).*

- [x] **Contraste y ritmo visual en Home**
  - **`CategoryGrid`:** subir levemente el velo oscuro (`bg-black/15` → `bg-black/28` o degradado sutil) para mejorar lectura de *"Mesa de luz"*, *"Estrenos"* y *"Populares"*.
  - **`CollectionBanner` (Modo Oscuro):** darle mayor diferenciación tonal frente a `#111111` y `CustomDesignBanner`.
  - **`CustomDesignBanner`:** el wireframe invertido en oscuro se ve excelente; sumar un indicador discreto tipo `"Consultar a medida →"` para dejar claro que es clickeable.
  - **Menú móvil (Modo Oscuro):** agregar sombra/borde o backdrop para que no se funda con el contenido de fondo.

---

## Orden sugerido para la próxima iteración (Fixes)

1. **Bloque 1 (Críticos + Crossfade):** `SyntaxError`/FOUC en `layout.tsx`, `@media (hover: hover)` + toggle táctil, crossfade de 1 sola capa, aislar `group` en cards/detalle, Lightbox sincronizado y miniaturas dark en `CartDrawer`.
2. **Bloque 2 (UX + Redes):** banner dinámico en `/productos`, `scroll-mt-36` en `/contacto`, sync miniaturas↔variantes, doble `×` en buscador, footer mobile vs botón WhatsApp, URL limpia de Instagram.
3. **Bloque 3 (Estética Productos + Home):** rediseño fino de `ProductCard` (botón, hairline, precios enteros, swatches), contraste de `CategoryGrid` / `CollectionBanner` y curaduría de destacadas en Home.
