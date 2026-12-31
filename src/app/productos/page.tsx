import type { Metadata } from "next";
import { getProductRepository } from "@/lib/repositories/product.repository";
import { ProductCatalogClient } from "@/components/products/ProductCatalogClient";
import { siteConfig } from "@/config/site";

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

  const heading =
    initialCollection === "estrenos"
      ? "Estrenos"
      : initialCollection === "populares"
        ? "Populares"
        : "Colección completa";

  const subtitle =
    initialCollection === "estrenos"
      ? "Las últimas piezas diseñadas y fabricadas en nuestro taller."
      : initialCollection === "populares"
        ? "Las piezas más elegidas de nuestra colección."
        : "Cada pieza se diseña y produce en nuestro taller.";

  return (
    <>
      <section className="bg-[#111111] dark:bg-[#1A1917] dark:border-b dark:border-[#2B2926] text-white py-12 sm:py-14 transition-colors duration-300">
        <div className="container-site">
          <p className="text-[12px] tracking-[0.11em] uppercase text-white/80 dark:text-[#C5C0B7]">
            {siteConfig.brand.collectionLabel}
          </p>
          <h1 className="font-editorial text-[42px] sm:text-[56px] leading-[1.05] text-white dark:text-[#F5F2EC] mt-2">
            {heading}
          </h1>
          <p className="text-[14.5px] text-white/80 dark:text-[#B5B0A8] mt-2.5 max-w-xl">
            {subtitle}
          </p>
        </div>
      </section>

      <section className="py-12 sm:py-14 bg-white dark:bg-[#111111] transition-colors duration-300">
        <div className="container-site">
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
        </div>
      </section>
    </>
  );
}
