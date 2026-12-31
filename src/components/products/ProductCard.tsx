"use client";

import Image from "next/image";
import Link from "next/link";
import type { Product } from "@/types/product";
import { formatARSDisplay } from "@/lib/format";
import { useCart } from "@/context/cart-context";

interface ProductCardProps {
  product: Product;
}

export function ProductCard({ product }: ProductCardProps) {
  const { addItem } = useCart();
  const coverImage = product.images[0];
  const coverDarkImage = product.darkImages?.[0] ?? null;
  const fallbackHoverImage = !coverDarkImage ? product.images[1] : null;
  const categoryLabel = product.subcategoryName ?? product.categoryName ?? null;
  const hasMultipleVariants = product.variants.length > 1;

  return (
    <article className="flex flex-col h-full">
      <Link
        href={`/productos/${product.slug}`}
        className="swap-trigger group/media relative aspect-square w-full bg-[#EFEFEF] dark:bg-[#1A1A1A] ring-1 ring-inset ring-black/[0.06] dark:ring-white/[0.08] overflow-hidden block transition-colors duration-300"
      >
        {coverImage ? (
          coverDarkImage ? (
            <>
              <Image
                src={coverImage}
                alt={product.name}
                fill
                sizes="(max-width: 640px) 100vw, (max-width: 1024px) 50vw, 25vw"
                className="object-cover object-center transition-transform duration-500 ease-out theme-swap-base group-hover/media:scale-[1.03]"
              />
              <Image
                src={coverDarkImage}
                alt={`${product.name} — vista oscura`}
                fill
                sizes="(max-width: 640px) 100vw, (max-width: 1024px) 50vw, 25vw"
                className="object-cover object-center transition-[opacity,transform] duration-500 ease-out theme-swap-overlay group-hover/media:scale-[1.03]"
              />
            </>
          ) : (
            <>
              <Image
                src={coverImage}
                alt={product.name}
                fill
                sizes="(max-width: 640px) 100vw, (max-width: 1024px) 50vw, 25vw"
                className="object-cover object-center transition-transform duration-500 ease-out group-hover/media:scale-[1.03]"
              />
              {fallbackHoverImage && (
                <Image
                  src={fallbackHoverImage}
                  alt={`${product.name} — vista alternativa`}
                  fill
                  sizes="(max-width: 640px) 100vw, (max-width: 1024px) 50vw, 25vw"
                  className="object-cover object-center opacity-0 group-hover/media:opacity-100 transition-[opacity,transform] duration-500 ease-out group-hover/media:scale-[1.03]"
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

      <div className="mt-3.5 flex flex-col items-start flex-1">
        {categoryLabel && (
          <span className="text-[11px] uppercase tracking-[0.11em] text-[#7A756C] dark:text-[#8F8A82]">
            {categoryLabel}
          </span>
        )}

        <Link
          href={`/productos/${product.slug}`}
          className="mt-0.5 text-[15px] text-[#2B2B2B] dark:text-[#DEDAD2] hover:text-black dark:hover:text-white transition-colors leading-snug"
        >
          {product.displayName ?? product.name}
        </Link>

        <div className="mt-1.5 flex items-center justify-between gap-3 w-full">
          <p className="text-[18px] font-semibold text-[#141414] dark:text-[#F5F2EC] tracking-[-0.01em]">
            {formatARSDisplay(product.price)}
          </p>

          {hasMultipleVariants && (
            <div
              className="flex items-center gap-1.5"
              aria-label={`${product.variants.length} colores disponibles`}
            >
              {product.variants.slice(0, 5).map((variant) => (
                <span
                  key={variant.id}
                  title={variant.name}
                  className="w-3 h-3 rounded-full border border-black/20 dark:border-white/25 shrink-0"
                  style={{ backgroundColor: variant.colorHex }}
                />
              ))}
              {product.variants.length > 5 && (
                <span className="text-[11px] text-[#777777] dark:text-[#9E9990]">
                  +{product.variants.length - 5}
                </span>
              )}
            </div>
          )}
        </div>

        <div className="mt-auto pt-3.5 w-full">
          <button
            type="button"
            onClick={() => addItem(product)}
            className="w-full sm:w-auto border border-[#2C2C2C] bg-white hover:bg-[#141414] hover:border-[#141414] text-[#1C1C1C] hover:text-white dark:border-[#34322F] dark:bg-[#1B1A18] dark:text-[#E8E4DC] dark:hover:bg-[#F2EFE9] dark:hover:border-[#F2EFE9] dark:hover:text-[#141414] text-[13px] font-normal px-5 py-2 transition-colors cursor-pointer"
          >
            Agregar al carrito
          </button>
        </div>
      </div>
    </article>
  );
}
