import type { Metadata } from "next";
import { getProductRepository } from "@/lib/repositories/product.repository";
import { ProductCatalogClient } from "@/components/products/ProductCatalogClient";

export const revalidate = 3600;

export const metadata: Metadata = {
  title: "Colección",
  description:
    "Catálogo completo de lámparas colgantes y veladores escultóricos diseñados y fabricados en nuestro taller.",
};

interface ProductsPageProps {
  searchParams: Promise<{
    categoria?: string;
    subcategoria?: string;
    coleccion?: string;
    q?: string;
    orden?: string;
  }>;
}

export default async function ProductsPage({ searchParams }: ProductsPageProps) {
  const params = await searchParams;
  const repo = getProductRepository();
  const [products, categories] = await Promise.all([
    repo.findMany(),
    repo.findCategories(),
  ]);

  const initialCollection =
    params.coleccion === "estrenos" || params.coleccion === "populares"
      ? params.coleccion
      : "todas";

  return (
    <ProductCatalogClient
      initialProducts={products}
      categories={categories}
      initialCategory={params.categoria ?? "todos"}
      initialSubcategory={params.subcategoria ?? "todas"}
      initialCollection={initialCollection}
      initialQuery={params.q ?? ""}
      initialSort={
        params.orden === "recientes"
          ? "newest"
          : params.orden === "precio-asc"
            ? "price-asc"
            : params.orden === "precio-desc"
              ? "price-desc"
              : "featured"
      }
    />
  );
}
