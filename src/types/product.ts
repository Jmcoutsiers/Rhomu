export type CategorySlug = string;

export interface Subcategory {
  id: string;
  categoryId: string;
  name: string;
}

export interface Category {
  id: string;
  slug: CategorySlug;
  name: string;
  displayLines: string[];
  description: string;
  image: string | null;
  href: string;
  featuredOnHome: boolean;
  sortOrder: number;
  subcategories?: Subcategory[];
}

export interface ProductVariant {
  id: string;
  name: string;
  colorHex: string;
  priceDelta?: number;
}

export interface ProductSpecs {
  dimensions: string;
  material: string;
  bulbSocket: string;
  cordLength: string;
  leadTime: string;
}

export interface Product {
  id: string;
  code?: string;
  slug: string;
  name: string;
  /** Permite renderizar superíndices tipográficos fieles a la marca (ej: cumulus²) */
  displayName?: string;
  shortDescription: string;
  description: string;
  price: number;
  featured: boolean;
  isNew?: boolean;
  isPopular?: boolean;
  active: boolean;
  categories: CategorySlug[];
  categoryId?: string;
  categoryName?: string;
  categorySlug?: string;
  subcategoryId?: string | null;
  subcategoryName?: string | null;
  images: string[];
  /** Imagen oscura emparejada por índice con `images` (null si esa foto no tiene versión dark) */
  darkImages?: (string | null)[];
  variants: ProductVariant[];
  specs: Partial<ProductSpecs>;
  createdAt: string;
  updatedAt: string;
}

export type ProductSortOption =
  | "featured"
  | "price-asc"
  | "price-desc"
  | "newest";

export type ProductCollectionFilter = "todas" | "estrenos" | "populares";

export interface ProductQueryFilters {
  category?: string;
  subcategory?: string;
  collection?: "estrenos" | "populares";
  featured?: boolean;
  query?: string;
  sort?: ProductSortOption;
  limit?: number;
}
