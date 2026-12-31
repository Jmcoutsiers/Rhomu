import Link from "next/link";
import type { Product } from "@/types/product";
import { ProductCard } from "@/components/products/ProductCard";

interface FeaturedProductsProps {
  products: Product[];
  totalProductsCount?: number;
}

export function FeaturedProducts({
  products,
  totalProductsCount,
}: FeaturedProductsProps) {
  if (products.length === 0) {
    return (
      <section
        className="py-14 sm:py-16 bg-white dark:bg-[#111111] transition-colors duration-300"
        aria-label="Catálogo"
      >
        <div className="container-site text-center max-w-xl">
          <h2 className="font-editorial text-[34px] text-[#141414] dark:text-[#F2EFE9]">
            Próximamente nuevas piezas
          </h2>
          <p className="text-[14.5px] text-[#666666] dark:text-[#9E9990] mt-2">
            Estamos actualizando la colección desde nuestro taller. Mientras
            tanto, podés escribirnos por WhatsApp para encargos a medida.
          </p>
          <Link
            href="/contacto"
            className="inline-block mt-6 bg-[#141414] hover:bg-[#333333] dark:bg-[#F2EFE9] dark:hover:bg-white text-white dark:text-[#141414] text-[13.5px] px-6 py-2.5 transition-colors"
          >
            Consultar por WhatsApp
          </Link>
        </div>
      </section>
    );
  }

  const total = totalProductsCount ?? products.length;

  return (
    <section
      className="py-14 sm:py-16 bg-white dark:bg-[#111111] transition-colors duration-300"
      aria-label="Piezas destacadas"
    >
      <div className="container-site">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-x-6 gap-y-11">
          {products.map((product) => (
            <ProductCard key={product.id} product={product} />
          ))}
        </div>

        {total > products.length && (
          <div className="mt-12 text-center">
            <Link
              href="/productos"
              className="inline-block border border-[#141414] dark:border-[#E8E4DC] text-[#141414] dark:text-[#F2EFE9] hover:bg-[#141414] dark:hover:bg-[#F2EFE9] hover:text-white dark:hover:text-[#141414] text-[14px] font-medium px-8 py-3 transition-colors"
            >
              Ver toda la colección ({total} piezas)
            </Link>
          </div>
        )}
      </div>
    </section>
  );
}
