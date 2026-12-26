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

  return (
    <>
      <section className="bg-[#111111] text-white py-12 sm:py-14">
        <div className="container-site">
          <p className="text-[12px] tracking-[0.11em] uppercase text-white/80">
            {siteConfig.brand.collectionLabel}
          </p>
          <h1 className="font-editorial text-[42px] sm:text-[56px] leading-[1.05] mt-2">
            Colección completa
          </h1>
          <p className="text-[14.5px] text-white/80 mt-2.5 max-w-xl">
            Cada pieza se diseña y produce en nuestro taller. Envíos a todo el
            país y hasta 12 cuotas.
          </p>
        </div>
      </section>

      <section className="py-12 sm:py-14 bg-white">
        <div className="container-site">
          <ProductCatalogClient
            initialProducts={products}
            categories={categories}
            initialCategory={params.categoria ?? "todos"}
            initialSubcategory={params.subcategoria ?? "todas"}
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
