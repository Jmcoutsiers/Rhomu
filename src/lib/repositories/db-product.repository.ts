import { unstable_cache } from "next/cache";
import type {
  Category,
  Product,
  ProductQueryFilters,
  ProductVariant,
  Subcategory,
} from "@/types/product";
import { getDb } from "@/lib/db";
import type { IProductRepository } from "./product.repository";

export const CATALOG_CACHE_TAG = "catalogo";

interface CategoriaRow {
  id: string;
  nombre: string;
  slug: string;
  imagen_url: string | null;
}

interface SubcategoriaRow {
  id: string;
  categoria_id: string;
  nombre: string;
}

interface ProductoPublicoRow {
  id: string;
  codigo: string;
  nombre: string;
  slug: string;
  descripcion: string;
  categoria_id: string;
  categoria_nombre: string;
  categoria_slug: string;
  subcategoria_id: string | null;
  subcategoria_nombre: string | null;
  precio_venta: string;
  es_estreno: boolean;
  es_popular: boolean;
  updated_at: Date | string;
}

interface ImagenPublicaRow {
  id: string;
  producto_id: string;
  url: string;
  orden: number;
  es_portada: boolean;
}

interface VariantePublicaRow {
  id: string;
  producto_id: string;
  nombre: string;
  color_hex: string;
  precio_delta: string;
}

interface CatalogSnapshot {
  categories: Category[];
  products: Product[];
}

function normalizeSearchText(text: string): string {
  return text
    .trim()
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "");
}

function sanitizeImageUrl(url: string | null | undefined): string | null {
  if (!url) return null;
  const trimmed = url.trim();
  if (
    trimmed.startsWith("/") ||
    trimmed.startsWith("http://") ||
    trimmed.startsWith("https://")
  ) {
    return trimmed;
  }
  return null;
}

function buildDisplayLines(name: string): string[] {
  const words = name.trim().split(/\s+/);
  if (words.length <= 1) return [name];
  return [words[0], words.slice(1).join(" ")];
}

function parseImageFilename(url: string): {
  isDark: boolean;
  slot: number | null;
} {
  const cleanPath = url.split("?", 1)[0];
  const filename = cleanPath.slice(cleanPath.lastIndexOf("/") + 1);
  const stem = filename.replace(/\.[^.]+$/, "");

  const numberedDarkMatch = stem.match(/(?:_|-)(\d+)(?:_|-)dark$/i);
  if (numberedDarkMatch) {
    const slot = Number.parseInt(numberedDarkMatch[1], 10);
    return { isDark: true, slot: Number.isFinite(slot) ? slot : 1 };
  }

  if (/(?:_|-)dark$/i.test(stem)) {
    return { isDark: true, slot: 1 };
  }

  const numMatch = stem.match(/(?:_|-)(\d+)$/);
  if (numMatch) {
    const slot = Number.parseInt(numMatch[1], 10);
    return { isDark: false, slot: Number.isFinite(slot) ? slot : null };
  }

  return { isDark: false, slot: null };
}

interface SnapshotQueryRow {
  categories: CategoriaRow[];
  subcategories: SubcategoriaRow[];
  products: ProductoPublicoRow[];
  images: ImagenPublicaRow[];
  variants: VariantePublicaRow[];
}

let inFlightSnapshot: Promise<CatalogSnapshot> | null = null;

async function fetchCatalogSnapshotFromDb(): Promise<CatalogSnapshot> {
  if (inFlightSnapshot) {
    return inFlightSnapshot;
  }

  inFlightSnapshot = (async () => {
    const sql = getDb();

    // Una sola consulta sobre las 5 vistas públicas (rol web_app solo lectura).
    // Evita contención/pipelining sobre Supavisor Transaction Mode (puerto 6543)
    // y reduce 5 round-trips a 1 solo viaje de red.
    const [row] = await sql<SnapshotQueryRow[]>`
      SELECT
        COALESCE(
          (
            SELECT json_agg(t)
            FROM (
              SELECT id, nombre, slug, imagen_url
              FROM public.vw_categorias_publicas
              ORDER BY nombre ASC
            ) t
          ),
          '[]'::json
        ) AS categories,
        COALESCE(
          (
            SELECT json_agg(t)
            FROM (
              SELECT id, categoria_id, nombre
              FROM public.vw_subcategorias_publicas
              ORDER BY nombre ASC
            ) t
          ),
          '[]'::json
        ) AS subcategories,
        COALESCE(
          (
            SELECT json_agg(t)
            FROM (
              SELECT
                id, codigo, nombre, slug, descripcion,
                categoria_id, categoria_nombre, categoria_slug,
                subcategoria_id, subcategoria_nombre,
                precio_venta, es_estreno, es_popular, updated_at
              FROM public.vw_productos_publicos
              ORDER BY updated_at DESC, nombre ASC
            ) t
          ),
          '[]'::json
        ) AS products,
        COALESCE(
          (
            SELECT json_agg(t)
            FROM (
              SELECT id, producto_id, url, orden, es_portada
              FROM public.vw_producto_imagenes_publicas
              ORDER BY producto_id, es_portada DESC, orden ASC
            ) t
          ),
          '[]'::json
        ) AS images,
        COALESCE(
          (
            SELECT json_agg(t)
            FROM (
              SELECT id, producto_id, nombre, color_hex, precio_delta
              FROM public.vw_producto_variantes_publicas
              ORDER BY producto_id, nombre ASC
            ) t
          ),
          '[]'::json
        ) AS variants
    `;

    const parseJsonArray = <T,>(value: T[] | string | null | undefined): T[] => {
      if (!value) return [];
      if (Array.isArray(value)) return value;
      if (typeof value === "string") {
        try {
          const parsed = JSON.parse(value);
          return Array.isArray(parsed) ? parsed : [];
        } catch {
          return [];
        }
      }
      return [];
    };

    const catRows = parseJsonArray<CategoriaRow>(row?.categories);
    const subRows = parseJsonArray<SubcategoriaRow>(row?.subcategories);
    const prodRows = parseJsonArray<ProductoPublicoRow>(row?.products);
    const imgRows = parseJsonArray<ImagenPublicaRow>(row?.images);
    const varRows = parseJsonArray<VariantePublicaRow>(row?.variants);

    const subcatsByCat = new Map<string, Subcategory[]>();
    for (const s of subRows) {
      const list = subcatsByCat.get(s.categoria_id) ?? [];
      list.push({
        id: s.id,
        categoryId: s.categoria_id,
        name: s.nombre,
      });
      subcatsByCat.set(s.categoria_id, list);
    }

    const rawImagesByProduct = new Map<
      string,
      { light: { url: string; slot: number | null }[]; dark: { url: string; slot: number }[] }
    >();
    for (const img of imgRows) {
      const safeUrl = sanitizeImageUrl(img.url);
      if (!safeUrl) continue;
      const bucket = rawImagesByProduct.get(img.producto_id) ?? {
        light: [],
        dark: [],
      };
      const parsed = parseImageFilename(safeUrl);
      if (parsed.isDark) {
        bucket.dark.push({ url: safeUrl, slot: parsed.slot ?? 1 });
      } else {
        bucket.light.push({ url: safeUrl, slot: parsed.slot });
      }
      rawImagesByProduct.set(img.producto_id, bucket);
    }

    const imagesByProduct = new Map<string, string[]>();
    const darkImagesByProduct = new Map<string, (string | null)[]>();
    for (const [productId, bucket] of rawImagesByProduct.entries()) {
      const darkBySlot = new Map<number, string>();
      for (const d of bucket.dark) {
        if (!darkBySlot.has(d.slot)) {
          darkBySlot.set(d.slot, d.url);
        }
      }

      const lightUrls: string[] = [];
      const pairedDarks: (string | null)[] = [];

      bucket.light.forEach((item, idx) => {
        lightUrls.push(item.url);
        const slot = item.slot ?? idx + 1;
        const matchedDark =
          darkBySlot.get(slot) ??
          (idx === 0 ? (darkBySlot.get(1) ?? bucket.dark[0]?.url ?? null) : null);
        pairedDarks.push(matchedDark);
      });

      imagesByProduct.set(productId, lightUrls);
      darkImagesByProduct.set(productId, pairedDarks);
    }

    const variantsByProduct = new Map<string, ProductVariant[]>();
    for (const v of varRows) {
      const list = variantsByProduct.get(v.producto_id) ?? [];
      list.push({
        id: v.id,
        name: v.nombre,
        colorHex: v.color_hex,
        priceDelta: Number(v.precio_delta),
      });
      variantsByProduct.set(v.producto_id, list);
    }

    const categories: Category[] = catRows.map((c, index) => ({
      id: c.id,
      slug: c.slug,
      name: c.nombre,
      displayLines: buildDisplayLines(c.nombre),
      description: "",
      image: sanitizeImageUrl(c.imagen_url),
      href: `/productos?categoria=${encodeURIComponent(c.slug)}`,
      featuredOnHome: true,
      sortOrder: index + 1,
      subcategories: subcatsByCat.get(c.id) ?? [],
    }));

    const products: Product[] = prodRows.map((p) => {
      const isoDate =
        p.updated_at instanceof Date
          ? p.updated_at.toISOString()
          : new Date(p.updated_at).toISOString();
      const descripcion = p.descripcion ?? "";
      const firstLine = descripcion.split(/\r?\n/)[0]?.trim() ?? "";
      const variants = variantsByProduct.get(p.id) ?? [];

      return {
        id: p.id,
        code: p.codigo,
        slug: p.slug,
        name: p.nombre,
        shortDescription: firstLine,
        description: descripcion,
        price: Number(p.precio_venta),
        featured: true,
        isNew: Boolean(p.es_estreno),
        isPopular: Boolean(p.es_popular),
        active: true,
        categories: [p.categoria_slug],
        categoryId: p.categoria_id,
        categoryName: p.categoria_nombre,
        categorySlug: p.categoria_slug,
        subcategoryId: p.subcategoria_id,
        subcategoryName: p.subcategoria_nombre,
        images: imagesByProduct.get(p.id) ?? [],
        darkImages: darkImagesByProduct.get(p.id) ?? [],
        variants,
        specs: {},
        createdAt: isoDate,
        updatedAt: isoDate,
      };
    });

    return { categories, products };
  })();

  try {
    return await inFlightSnapshot;
  } finally {
    inFlightSnapshot = null;
  }
}

const getCachedCatalogSnapshot = unstable_cache(
  fetchCatalogSnapshotFromDb,
  ["rhomu-catalogo-publico-v4"],
  {
    tags: [CATALOG_CACHE_TAG],
    revalidate: 3600,
  }
);

/**
 * Repositorio PostgreSQL/Supabase de solo lectura sobre las vistas públicas.
 * Compatible con Next.js 15 App Router + revalidación on-demand (`revalidateTag('catalogo')`).
 */
export class DbProductRepository implements IProductRepository {
  private async loadSnapshot(): Promise<CatalogSnapshot> {
    return getCachedCatalogSnapshot();
  }

  async findMany(filters: ProductQueryFilters = {}): Promise<Product[]> {
    const { products } = await this.loadSnapshot();
    let results = [...products];

    if (filters.collection === "estrenos") {
      results = results.filter((p) => Boolean(p.isNew));
    } else if (filters.collection === "populares") {
      results = results.filter((p) => Boolean(p.isPopular));
    }

    if (filters.category && filters.category !== "todos") {
      const targetCat = normalizeSearchText(filters.category);
      results = results.filter(
        (p) =>
          p.categorySlug === filters.category ||
          normalizeSearchText(p.categorySlug ?? "") === targetCat ||
          p.categories.includes(filters.category!)
      );
    }

    if (filters.subcategory && filters.subcategory !== "todas") {
      const targetSub = normalizeSearchText(filters.subcategory);
      results = results.filter(
        (p) =>
          p.subcategoryId === filters.subcategory ||
          (p.subcategoryName != null &&
            normalizeSearchText(p.subcategoryName) === targetSub)
      );
    }

    if (filters.query && filters.query.trim().length > 0) {
      const normalized = normalizeSearchText(filters.query);
      results = results.filter((p) => {
        const haystack = normalizeSearchText(
          `${p.name} ${p.description} ${p.categoryName ?? ""} ${p.subcategoryName ?? ""}`
        );
        return haystack.includes(normalized);
      });
    }

    switch (filters.sort) {
      case "price-asc":
        results.sort((a, b) => a.price - b.price);
        break;
      case "price-desc":
        results.sort((a, b) => b.price - a.price);
        break;
      case "newest":
      case "featured":
      default:
        results.sort(
          (a, b) =>
            new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime()
        );
        break;
    }

    if (filters.limit && filters.limit > 0) {
      results = results.slice(0, filters.limit);
    }

    return results;
  }

  async findFeatured(limit = 8): Promise<Product[]> {
    return this.findMany({ limit });
  }

  async findBySlug(slug: string): Promise<Product | null> {
    const { products } = await this.loadSnapshot();
    return products.find((p) => p.slug === slug) ?? null;
  }

  async findRelated(product: Product, limit = 4): Promise<Product[]> {
    const { products } = await this.loadSnapshot();
    const others = products.filter((p) => p.id !== product.id);
    const sameCategory = others.filter(
      (p) =>
        product.categorySlug != null && p.categorySlug === product.categorySlug
    );
    const fallback = others.filter((p) => !sameCategory.includes(p));
    return [...sameCategory, ...fallback].slice(0, limit);
  }

  async findCategories(onlyHome = false): Promise<Category[]> {
    const { categories } = await this.loadSnapshot();
    const list = onlyHome
      ? categories.filter((c) => c.featuredOnHome)
      : categories;
    return [...list].sort((a, b) => a.sortOrder - b.sortOrder);
  }
}
