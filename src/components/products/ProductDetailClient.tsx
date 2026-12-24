"use client";

import { useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { Check, Truck, ShieldCheck } from "lucide-react";
import type { Product } from "@/types/product";
import { useCart } from "@/context/cart-context";
import { buildWhatsAppUrl, formatARS, formatARSWhole } from "@/lib/format";
import { siteConfig } from "@/config/site";

interface ProductDetailClientProps {
  product: Product;
}

export function ProductDetailClient({ product }: ProductDetailClientProps) {
  const { addItem } = useCart();
  const [selectedVariantId, setSelectedVariantId] = useState(
    product.variants[0]?.id ?? ""
  );
  const [quantity, setQuantity] = useState(1);

  const selectedVariant =
    product.variants.find((v) => v.id === selectedVariantId) ??
    product.variants[0];

  const isOutOfStock = product.stock <= 0;
  const maxQty = Math.max(1, selectedVariant?.stock ?? product.stock);

  const consultMessage = `Hola! Quiero consultar por "${product.displayName ?? product.name}"${
    selectedVariant ? ` en color ${selectedVariant.name}` : ""
  }.`;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-14 items-start">
      {/* Galería */}
      <div className="lg:col-span-7">
        <div className="relative aspect-square w-full bg-[#EFEFEF] overflow-hidden">
          <Image
            src={product.images[0]}
            alt={product.name}
            fill
            priority
            sizes="(max-width: 1024px) 100vw, 58vw"
            className="object-cover object-center"
          />
        </div>
      </div>

      {/* Información y compra */}
      <div className="lg:col-span-5 space-y-6">
        <div className="space-y-2 border-b border-[#EAEAEA] pb-6">
          <nav className="text-[12.5px] text-[#777777] flex items-center gap-2">
            <Link href="/" className="hover:text-black">
              Inicio
            </Link>
            <span>/</span>
            <Link href="/productos" className="hover:text-black">
              Productos
            </Link>
          </nav>

          <h1 className="font-editorial text-[40px] sm:text-[48px] text-[#141414] leading-[1.08]">
            {product.displayName ?? product.name}
          </h1>

          <p className="text-[26px] font-bold text-[#141414] pt-1">
            {formatARS(product.price)}
          </p>

          <p className="text-[13px] text-[#666666]">
            {siteConfig.commerce.installmentsText} · Envío gratis desde{" "}
            {formatARSWhole(siteConfig.commerce.freeShippingThreshold)}
          </p>
        </div>

        <p className="text-[14.5px] leading-relaxed text-[#444444]">
          {product.description}
        </p>

        {/* Selector de color / variante */}
        {product.variants.length > 0 && (
          <div className="space-y-2.5">
            <p className="text-[13px] text-[#333333]">
              Color:{" "}
              <span className="font-medium text-[#141414]">
                {selectedVariant?.name}
              </span>
            </p>
            <div className="flex flex-wrap items-center gap-2.5">
              {product.variants.map((variant) => {
                const active = variant.id === selectedVariant?.id;
                return (
                  <button
                    key={variant.id}
                    type="button"
                    onClick={() => {
                      setSelectedVariantId(variant.id);
                      setQuantity(1);
                    }}
                    className={`inline-flex items-center gap-2 px-3 py-1.5 border text-[13px] transition-colors cursor-pointer ${
                      active
                        ? "border-[#141414] bg-[#FAFAFA] text-[#141414]"
                        : "border-[#DEDEDE] text-[#555555] hover:border-[#999999]"
                    }`}
                  >
                    <span
                      className="w-4 h-4 rounded-full border border-black/15 shrink-0"
                      style={{ backgroundColor: variant.colorHex }}
                    />
                    <span>{variant.name}</span>
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {/* Stock + CTA */}
        <div className="space-y-3 pt-2">
          {product.stock === 1 && (
            <p className="text-[13px] text-[#B4381A] font-medium">
              ¡Última unidad disponible!
            </p>
          )}

          <div className="flex items-stretch gap-3">
            <div className="inline-flex items-center border border-[#D4D4D4]">
              <button
                type="button"
                onClick={() => setQuantity((q) => Math.max(1, q - 1))}
                className="w-10 h-11 text-[16px] hover:bg-[#F5F5F5] cursor-pointer"
                aria-label="Restar cantidad"
              >
                −
              </button>
              <span className="w-10 text-center text-[14px]">{quantity}</span>
              <button
                type="button"
                onClick={() => setQuantity((q) => Math.min(maxQty, q + 1))}
                disabled={quantity >= maxQty}
                className="w-10 h-11 text-[16px] hover:bg-[#F5F5F5] disabled:opacity-35 cursor-pointer"
                aria-label="Sumar cantidad"
              >
                +
              </button>
            </div>

            <button
              type="button"
              disabled={isOutOfStock}
              onClick={() =>
                addItem(product, selectedVariant?.name, quantity)
              }
              className="flex-1 bg-[#3D3D3D] hover:bg-[#141414] disabled:bg-[#B5B5B5] text-white text-[14.5px] font-medium px-6 py-3 transition-colors cursor-pointer"
            >
              {isOutOfStock ? "Sin stock" : "Comprar"}
            </button>
          </div>

          <a
            href={buildWhatsAppUrl(consultMessage)}
            target="_blank"
            rel="noopener noreferrer"
            className="block w-full text-center border border-[#333333] text-[#1c1c1c] hover:bg-[#F5F5F5] text-[13.5px] py-2.5 transition-colors"
          >
            Consultar medidas o color personalizado por WhatsApp
          </a>
        </div>

        {/* Ficha técnica */}
        <div className="border-t border-[#EAEAEA] pt-6 space-y-3">
          <h2 className="text-[12px] uppercase tracking-[0.12em] text-[#141414] font-medium">
            Especificaciones
          </h2>
          <dl className="divide-y divide-[#F0F0F0] text-[13.5px]">
            <div className="py-2.5 flex justify-between gap-4">
              <dt className="text-[#666666]">Dimensiones</dt>
              <dd className="text-[#1c1c1c] text-right">
                {product.specs.dimensions}
              </dd>
            </div>
            <div className="py-2.5 flex justify-between gap-4">
              <dt className="text-[#666666]">Material</dt>
              <dd className="text-[#1c1c1c] text-right">
                {product.specs.material}
              </dd>
            </div>
            <div className="py-2.5 flex justify-between gap-4">
              <dt className="text-[#666666]">Portalámpara</dt>
              <dd className="text-[#1c1c1c] text-right">
                {product.specs.bulbSocket}
              </dd>
            </div>
            <div className="py-2.5 flex justify-between gap-4">
              <dt className="text-[#666666]">Cable</dt>
              <dd className="text-[#1c1c1c] text-right">
                {product.specs.cordLength}
              </dd>
            </div>
            <div className="py-2.5 flex justify-between gap-4">
              <dt className="text-[#666666]">Plazo</dt>
              <dd className="text-[#1c1c1c] text-right">
                {product.specs.leadTime}
              </dd>
            </div>
          </dl>
        </div>

        <div className="bg-[#F6F6F6] p-4 space-y-2 text-[12.5px] text-[#444444]">
          <p className="flex items-center gap-2">
            <Truck className="w-4 h-4 shrink-0" strokeWidth={1.5} />
            Envíos seguros a todo el país con embalaje protector.
          </p>
          <p className="flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 shrink-0" strokeWidth={1.5} />
            Fabricación propia en nuestro taller · garantía directa.
          </p>
          <p className="flex items-center gap-2">
            <Check className="w-4 h-4 shrink-0" strokeWidth={1.5} />
            Adaptamos medidas y colores bajo pedido.
          </p>
        </div>
      </div>
    </div>
  );
}
