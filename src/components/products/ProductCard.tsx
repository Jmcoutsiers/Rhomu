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
  const isOutOfStock = product.stock <= 0;
  const isLastUnit = product.stock === 1;

  return (
    <article className="group flex flex-col">
      <Link
        href={`/productos/${product.slug}`}
        className="relative aspect-square w-full bg-[#EFEFEF] overflow-hidden block"
      >
        <Image
          src={product.images[0]}
          alt={product.name}
          fill
          sizes="(max-width: 640px) 100vw, (max-width: 1024px) 50vw, 25vw"
          className="object-cover object-center transition-transform duration-500 ease-out group-hover:scale-[1.04]"
        />
      </Link>

      <div className="mt-4 flex flex-col items-start flex-1">
        <Link
          href={`/productos/${product.slug}`}
          className="text-[15px] text-[#333333] hover:text-black transition-colors"
        >
          {product.displayName ?? product.name}
        </Link>

        <p className="mt-1.5 text-[19px] font-bold text-[#141414] tracking-[-0.01em]">
          {formatARS(product.price)}
        </p>

        <div className="min-h-[22px] mt-1">
          {isOutOfStock ? (
            <span className="text-[13px] text-[#999999]">Sin stock</span>
          ) : isLastUnit ? (
            <span className="text-[13px] text-[#666666]">¡Última unidad!</span>
          ) : null}
        </div>

        <button
          type="button"
          disabled={isOutOfStock}
          onClick={() => addItem(product)}
          className="mt-2.5 bg-[#404040] hover:bg-[#1C1C1C] disabled:bg-[#B5B5B5] disabled:cursor-not-allowed text-white text-[13.5px] font-normal px-5 py-2 transition-colors cursor-pointer"
        >
          {isOutOfStock ? "Agotado" : "Comprar"}
        </button>
      </div>
    </article>
  );
}
