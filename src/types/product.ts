export type CategorySlug =
  | "estrenos"
  | "populares"
  | "mesa-de-luz"
  | "colgantes"
  | "nuestro-taller";

export interface Category {
  id: string;
  slug: CategorySlug;
  name: string;
  displayLines: string[];
  description: string;
  image: string;
  href: string;
  featuredOnHome: boolean;
  sortOrder: number;
}

export interface ProductVariant {
  id: string;
  name: string;
  colorHex: string;
  stock: number;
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
  slug: string;
  name: string;
  /** Permite renderizar superíndices tipográficos fieles a la marca (ej: cumulus²) */
  displayName?: string;
  shortDescription: string;
  description: string;
  price: number;
  compareAtPrice?: number;
  stock: number;
  featured: boolean;
  active: boolean;
  categories: CategorySlug[];
  images: string[];
  variants: ProductVariant[];
  specs: ProductSpecs;
  createdAt: string;
  updatedAt: string;
}

export type ProductSortOption =
  | "featured"
  | "price-asc"
  | "price-desc"
  | "newest";

export interface ProductQueryFilters {
  category?: string;
  featured?: boolean;
  query?: string;
  sort?: ProductSortOption;
  limit?: number;
}
