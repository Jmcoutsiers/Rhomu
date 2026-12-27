import { SEED_CATEGORIES } from "@/data/categories";
import { SEED_PRODUCTS } from "@/data/products";
import type { Category, Product, ProductQueryFilters } from "@/types/product";
import type { IProductRepository } from "./product.repository";

export class MockProductRepository implements IProductRepository {
  async findMany(filters: ProductQueryFilters = {}): Promise<Product[]> {
    let results = SEED_PRODUCTS.filter((p) => p.active);

    if (filters.featured !== undefined) {
      results = results.filter((p) => p.featured === filters.featured);
    }

    if (filters.collection === "estrenos") {
      results = results.filter((p) => Boolean(p.isNew));
    } else if (filters.collection === "populares") {
      results = results.filter((p) => Boolean(p.isPopular));
    }

    if (filters.category && filters.category !== "todos") {
      results = results.filter((p) =>
        p.categories.includes(filters.category as Product["categories"][number])
      );
    }

    if (filters.query && filters.query.trim().length > 0) {
      const normalized = filters.query
        .trim()
        .toLowerCase()
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "");

      results = results.filter((p) => {
        const haystack = `${p.name} ${p.shortDescription} ${p.description} ${p.categories.join(" ")}`
          .toLowerCase()
          .normalize("NFD")
          .replace(/[\u0300-\u036f]/g, "");
        return haystack.includes(normalized);
      });
    }

    switch (filters.sort) {
      case "price-asc":
        results = [...results].sort((a, b) => a.price - b.price);
        break;
      case "price-desc":
        results = [...results].sort((a, b) => b.price - a.price);
        break;
      case "newest":
        results = [...results].sort(
          (a, b) =>
            new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime()
        );
        break;
      case "featured":
      default:
        results = [...results].sort((a, b) => Number(b.featured) - Number(a.featured));
        break;
    }

    if (filters.limit && filters.limit > 0) {
      results = results.slice(0, filters.limit);
    }

    return results;
  }

  async findFeatured(limit = 8): Promise<Product[]> {
    return this.findMany({ featured: true, limit });
  }

  async findBySlug(slug: string): Promise<Product | null> {
    return SEED_PRODUCTS.find((p) => p.active && p.slug === slug) ?? null;
  }

  async findRelated(product: Product, limit = 4): Promise<Product[]> {
    const others = SEED_PRODUCTS.filter(
      (p) => p.active && p.id !== product.id
    );
    const sameCategory = others.filter((p) =>
      p.categories.some((cat) => product.categories.includes(cat))
    );
    const fallback = others.filter((p) => !sameCategory.includes(p));
    return [...sameCategory, ...fallback].slice(0, limit);
  }

  async findCategories(onlyHome = false): Promise<Category[]> {
    const cats = onlyHome
      ? SEED_CATEGORIES.filter((c) => c.featuredOnHome)
      : SEED_CATEGORIES;
    return [...cats].sort((a, b) => a.sortOrder - b.sortOrder);
  }
}
