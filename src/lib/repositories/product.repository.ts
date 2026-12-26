import type { Category, Product, ProductQueryFilters } from "@/types/product";
import { MockProductRepository } from "./mock-product.repository";
import { DbProductRepository } from "./db-product.repository";

/**
 * Contrato agnóstico de persistencia para el catálogo.
 * Permite cambiar entre datos locales (mock) y una base de datos real (PostgreSQL/Supabase/Prisma)
 * sin modificar ninguna página, componente ni endpoint.
 */
export interface IProductRepository {
  findMany(filters?: ProductQueryFilters): Promise<Product[]>;
  findFeatured(limit?: number): Promise<Product[]>;
  findBySlug(slug: string): Promise<Product | null>;
  findRelated(product: Product, limit?: number): Promise<Product[]>;
  findCategories(onlyHome?: boolean): Promise<Category[]>;
}

let cachedSource: string | null = null;
let repositoryInstance: IProductRepository | null = null;

export function getProductRepository(): IProductRepository {
  const dataSource = process.env.DATA_SOURCE ?? "mock";

  if (repositoryInstance && cachedSource === dataSource) {
    return repositoryInstance;
  }

  cachedSource = dataSource;
  if (dataSource === "database") {
    repositoryInstance = new DbProductRepository();
  } else {
    repositoryInstance = new MockProductRepository();
  }

  return repositoryInstance;
}
