import type { Category, Product, ProductQueryFilters } from "@/types/product";
import type { IProductRepository } from "./product.repository";
import { MockProductRepository } from "./mock-product.repository";

/**
 * Adaptador preparado para Fase 2 (PostgreSQL + Prisma / Drizzle / Supabase).
 *
 * Pasos para activar la Base de Datos real:
 * 1. Crear el proyecto en Supabase o Neon y ejecutar `database/schema.sql`.
 * 2. Instalar el cliente elegido (ej: `@supabase/supabase-js` o `drizzle-orm` / `prisma`).
 * 3. Implementar los 5 métodos de abajo consultando `products`, `product_variants` y `categories`.
 * 4. Configurar `DATA_SOURCE=database` y `DATABASE_URL` en `.env.local`.
 */
export class DbProductRepository implements IProductRepository {
  private fallback = new MockProductRepository();

  private assertConfigured() {
    if (!process.env.DATABASE_URL) {
      console.warn(
        "[DbProductRepository] DATABASE_URL no configurada. Usando fallback local hasta conectar la BD."
      );
      return false;
    }
    return true;
  }

  async findMany(filters?: ProductQueryFilters): Promise<Product[]> {
    this.assertConfigured();
    // TODO(Fase 2): Reemplazar con query SQL/ORM contra la tabla `products`
    return this.fallback.findMany(filters);
  }

  async findFeatured(limit?: number): Promise<Product[]> {
    this.assertConfigured();
    return this.fallback.findFeatured(limit);
  }

  async findBySlug(slug: string): Promise<Product | null> {
    this.assertConfigured();
    return this.fallback.findBySlug(slug);
  }

  async findRelated(product: Product, limit?: number): Promise<Product[]> {
    this.assertConfigured();
    return this.fallback.findRelated(product, limit);
  }

  async findCategories(onlyHome?: boolean): Promise<Category[]> {
    this.assertConfigured();
    return this.fallback.findCategories(onlyHome);
  }
}
