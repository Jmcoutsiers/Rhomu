import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getProductRepository } from "@/lib/repositories/product.repository";
import { ProductDetailClient } from "@/components/products/ProductDetailClient";
import { ProductCard } from "@/components/products/ProductCard";
import { Reveal } from "@/components/motion/Reveal";

export const revalidate = 3600;

interface ProductPageProps {
  params: Promise<{ slug: string }>;
}

export async function generateMetadata({
  params,
}: ProductPageProps): Promise<Metadata> {
  const { slug } = await params;
  const repo = getProductRepository();
  const product = await repo.findBySlug(slug);

  if (!product) {
    return { title: "Pieza no encontrada" };
  }

  return {
    title: product.displayName ?? product.name,
    description: product.shortDescription,
  };
}

export default async function ProductDetailPage({ params }: ProductPageProps) {
  const { slug } = await params;
  const repo = getProductRepository();
  const product = await repo.findBySlug(slug);

  if (!product) {
    notFound();
  }

  const related = await repo.findRelated(product, 4);

  return (
    <>
      <section className="py-10 sm:py-14 bg-white dark:bg-[#111111] transition-colors duration-300">
        <div className="container-site">
          <ProductDetailClient product={product} />
        </div>
      </section>

      {related.length > 0 && (
        <section className="py-14 bg-[#FAFAFA] dark:bg-[#161615] border-t border-[#EFEFEF] dark:border-[#242321] transition-colors duration-300">
          <div className="container-site">
            <Reveal>
              <h2 className="font-editorial text-[34px] sm:text-[40px] text-[#141414] dark:text-[#F2EFE9] mb-8">
                También te puede interesar
              </h2>
            </Reveal>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-x-6 gap-y-10">
              {related.map((item, idx) => (
                <Reveal key={item.id} delay={idx * 55} className="h-full">
                  <ProductCard product={item} />
                </Reveal>
              ))}
            </div>
          </div>
        </section>
      )}
    </>
  );
}
