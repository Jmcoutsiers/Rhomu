"use client";

import Image from "next/image";
import Link from "next/link";
import type { Product } from "@/types/product";
import { formatARS } from "@/lib/format";
import { useCart } from "@/context/cart-context";

interface ProductCardProps {
  product: Product;
}

export function ProductCard({ product }: ProductCardProps) {
  const { addItem } = useCart();
  const coverImage = product.images[0];
  const coverDarkImage = product.darkImages?.[0] ?? null;
  const fallbackHoverImage = !coverDarkImage ? product.images[1] : null;

  return (
    <article className="group flex flex-col h-full">
      <Link
        href={`/productos/${product.slug}`}
        className="relative aspect-square w-full bg-[#EFEFEF] dark:bg-[#1A1A1A] overflow-hidden block transition-colors duration-300"
      >
        {coverImage ? (
          coverDarkImage ? (
            <>
              <Image
                src={coverImage}
                alt={product.name}
                fill
                sizes="(max-width: 640px) 100vw, (max-width: 1024px) 50vw, 25vw"
                className="object-cover object-center transition-all duration-500 ease-out theme-swap-light group-hover:scale-[1.03]"
              />
              <Image
                src={coverDarkImage}
                alt={`${product.name} — vista oscura`}
                fill
                sizes="(max-width: 640px) 100vw, (max-width: 1024px) 50vw, 25vw"
                className="object-cover object-center transition-all duration-500 ease-out theme-swap-dark group-hover:scale-[1.03]"
              />
            </>
          ) : (
            <>
              <Image
                src={coverImage}
                alt={product.name}
                fill
                sizes="(max-width: 640px) 100vw, (max-width: 1024px) 50vw, 25vw"
                className={`object-cover object-center transition-all duration-500 ease-out ${
                  fallbackHoverImage
                    ? "opacity-100 group-hover:opacity-0"
                    : "group-hover:scale-[1.04]"
                }`}
              />
              {fallbackHoverImage && (
                <Image
                  src={fallbackHoverImage}
                  alt={`${product.name} — vista alternativa`}
                  fill
                  sizes="(max-width: 640px) 100vw, (max-width: 1024px) 50vw, 25vw"
                  className="object-cover object-center opacity-0 group-hover:opacity-100 transition-all duration-500 ease-out group-hover:scale-[1.03]"
                />
              )}
            </>
          )
        ) : (
          <div className="w-full h-full flex flex-col items-center justify-center p-6 text-center bg-[#F4F2EE] dark:bg-[#1C1B19]">
            <span className="font-editorial text-[26px] text-[#7A756C] dark:text-[#9E9990]">
              rhomu
            </span>
            <span className="text-[11px] uppercase tracking-[0.14em] text-[#9A948A] dark:text-[#78736B] mt-1">
              Sin foto aún
            </span>
          </div>
        )}
      </Link>

      <div className="mt-4 flex flex-col items-start flex-1">
        <Link
          href={`/productos/${product.slug}`}
          className="text-[15px] text-[#333333] dark:text-[#D4D0C8] hover:text-black dark:hover:text-white transition-colors leading-snug"
        >
          {product.displayName ?? product.name}
        </Link>

        <p className="mt-1.5 text-[19px] font-bold text-[#141414] dark:text-[#F5F2EC] tracking-[-0.01em]">
          {formatARS(product.price)}
        </p>

        <div className="mt-auto pt-3.5">
          <button
            type="button"
            onClick={() => addItem(product)}
            className="bg-[#404040] hover:bg-[#1C1C1C] dark:bg-[#E8E4DC] dark:hover:bg-white text-white dark:text-[#141414] text-[13.5px] font-normal px-5 py-2 transition-colors cursor-pointer"
          >
            Agregar al carrito
          </button>
        </div>
      </div>
    </article>
  );
}
