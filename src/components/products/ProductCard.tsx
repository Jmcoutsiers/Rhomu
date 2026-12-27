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
  const hoverImage = product.images[1];

  return (
    <article className="group flex flex-col h-full">
      <Link
        href={`/productos/${product.slug}`}
        className="relative aspect-square w-full bg-[#EFEFEF] overflow-hidden block"
      >
        {coverImage ? (
          <>
            <Image
              src={coverImage}
              alt={product.name}
              fill
              sizes="(max-width: 640px) 100vw, (max-width: 1024px) 50vw, 25vw"
              className={`object-cover object-center transition-all duration-500 ease-out ${
                hoverImage
                  ? "opacity-100 group-hover:opacity-0"
                  : "group-hover:scale-[1.04]"
              }`}
            />
            {hoverImage && (
              <Image
                src={hoverImage}
                alt={`${product.name} — vista alternativa`}
                fill
                sizes="(max-width: 640px) 100vw, (max-width: 1024px) 50vw, 25vw"
                className="object-cover object-center opacity-0 group-hover:opacity-100 transition-all duration-500 ease-out group-hover:scale-[1.03]"
              />
            )}
          </>
        ) : (
          <div className="w-full h-full flex flex-col items-center justify-center p-6 text-center bg-[#F4F2EE]">
            <span className="font-editorial text-[26px] text-[#7A756C]">
              rhomu
            </span>
            <span className="text-[11px] uppercase tracking-[0.14em] text-[#9A948A] mt-1">
              Sin foto aún
            </span>
          </div>
        )}
      </Link>

      <div className="mt-4 flex flex-col items-start flex-1">
        <Link
          href={`/productos/${product.slug}`}
          className="text-[15px] text-[#333333] hover:text-black transition-colors leading-snug"
        >
          {product.displayName ?? product.name}
        </Link>

        <p className="mt-1.5 text-[19px] font-bold text-[#141414] tracking-[-0.01em]">
          {formatARS(product.price)}
        </p>

        <div className="mt-auto pt-3.5">
          <button
            type="button"
            onClick={() => addItem(product)}
            className="bg-[#404040] hover:bg-[#1C1C1C] text-white text-[13.5px] font-normal px-5 py-2 transition-colors cursor-pointer"
          >
            Agregar al carrito
          </button>
        </div>
      </div>
    </article>
  );
}
