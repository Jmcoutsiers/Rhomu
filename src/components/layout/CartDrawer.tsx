"use client";

import { useEffect } from "react";
import Image from "next/image";
import Link from "next/link";
import { X, Plus, Minus, Trash2, ShoppingBag } from "lucide-react";
import { MAX_CART_ITEM_QUANTITY, useCart } from "@/context/cart-context";
import { siteConfig } from "@/config/site";
import { buildWhatsAppUrl, formatARS, formatARSWhole } from "@/lib/format";

export function CartDrawer() {
  const {
    items,
    subtotal,
    isOpen,
    closeCart,
    updateQuantity,
    removeItem,
    clearCart,
  } = useCart();

  useEffect(() => {
    if (!isOpen) return;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") closeCart();
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => {
      document.body.style.overflow = prevOverflow;
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [isOpen, closeCart]);

  if (!isOpen) return null;

  const threshold = siteConfig.commerce.freeShippingThreshold;
  const remainingForFreeShipping = Math.max(0, threshold - subtotal);
  const progress = Math.min(100, (subtotal / threshold) * 100);

  const whatsappCheckoutMessage = [
    `Hola ${siteConfig.brand.name}! Quiero confirmar mi pedido:`,
    ...items.map(
      (i) =>
        `• ${i.quantity}x ${i.name}${i.variantName ? ` (${i.variantName})` : ""} — ${formatARS(i.unitPrice * i.quantity)}`
    ),
    `Subtotal: ${formatARS(subtotal)}`,
    remainingForFreeShipping === 0
      ? "Envío: Gratis (supera el mínimo)"
      : "Envío: A coordinar",
  ].join("\n");

  return (
    <div
      className="fixed inset-0 z-50 bg-black/45 flex justify-end"
      onClick={closeCart}
    >
      <aside
        className="w-full max-w-[420px] bg-white h-full flex flex-col shadow-2xl"
        onClick={(e) => e.stopPropagation()}
        aria-label="Carrito de compras"
      >
        {/* Header */}
        <div className="px-6 py-5 border-b border-[#EAEAEA] flex items-center justify-between">
          <h2 className="font-editorial text-[26px] text-[#141414]">
            Tu carrito
          </h2>
          <button
            type="button"
            onClick={closeCart}
            className="p-1 text-[#555555] hover:text-black cursor-pointer"
            aria-label="Cerrar carrito"
          >
            <X className="w-5 h-5" strokeWidth={1.5} />
          </button>
        </div>

        {/* Barra de envío gratis */}
        <div className="px-6 py-3.5 bg-[#F6F6F6] border-b border-[#EAEAEA]">
          {remainingForFreeShipping === 0 ? (
            <p className="text-[12.5px] text-[#1c1c1c] font-medium">
              ¡Tenés envío gratis en este pedido!
            </p>
          ) : (
            <p className="text-[12.5px] text-[#444444]">
              Te faltan{" "}
              <span className="font-semibold text-[#141414]">
                {formatARSWhole(remainingForFreeShipping)}
              </span>{" "}
              para tener envío gratis.
            </p>
          )}
          <div className="mt-2 h-1 w-full bg-[#E2E2E2] overflow-hidden">
            <div
              className="h-full bg-[#141414] transition-all duration-300"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>

        {/* Lista de items */}
        <div className="flex-1 overflow-y-auto px-6 py-4">
          {items.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center py-12">
              <ShoppingBag
                className="w-10 h-10 text-[#BDBDBD] mb-3"
                strokeWidth={1.2}
              />
              <p className="font-editorial text-[24px] text-[#222222]">
                Tu carrito está vacío
              </p>
              <p className="text-[13.5px] text-[#666666] mt-1 mb-6 max-w-[260px]">
                Explorá nuestra colección de piezas diseñadas y fabricadas en
                nuestro taller.
              </p>
              <Link
                href="/productos"
                onClick={closeCart}
                className="bg-[#3D3D3D] hover:bg-[#141414] text-white text-[13.5px] px-6 py-2.5 transition-colors"
              >
                Explorar colección
              </Link>
            </div>
          ) : (
            <ul className="divide-y divide-[#EEEEEE]">
              {items.map((item) => (
                <li
                  key={`${item.productId}-${item.variantName ?? "default"}`}
                  className="py-4 flex gap-4"
                >
                  <div className="relative w-20 h-20 bg-[#EFEFEF] shrink-0 overflow-hidden">
                    {item.image ? (
                      <Image
                        src={item.image}
                        alt={item.name}
                        fill
                        sizes="80px"
                        className="object-cover"
                      />
                    ) : (
                      <div className="w-full h-full flex items-center justify-center bg-[#F4F2EE] font-editorial text-[14px] text-[#7A756C]">
                        rhomu
                      </div>
                    )}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-start justify-between gap-2">
                      <Link
                        href={`/productos/${item.slug}`}
                        onClick={closeCart}
                        className="text-[14.5px] text-[#222222] hover:underline truncate"
                      >
                        {item.name}
                      </Link>
                      <button
                        type="button"
                        onClick={() =>
                          removeItem(item.productId, item.variantName)
                        }
                        className="text-[#888888] hover:text-[#141414] cursor-pointer"
                        aria-label={`Quitar ${item.name}`}
                      >
                        <Trash2 className="w-4 h-4" strokeWidth={1.5} />
                      </button>
                    </div>

                    {item.variantName && (
                      <p className="text-[12px] text-[#777777] mt-0.5">
                        {item.variantName}
                      </p>
                    )}

                    <div className="mt-3 flex items-center justify-between">
                      <div className="inline-flex items-center border border-[#DCDCDC]">
                        <button
                          type="button"
                          onClick={() =>
                            updateQuantity(
                              item.productId,
                              item.quantity - 1,
                              item.variantName
                            )
                          }
                          className="w-7 h-7 flex items-center justify-center text-[#333333] hover:bg-[#F4F4F4] cursor-pointer"
                          aria-label="Disminuir cantidad"
                        >
                          <Minus className="w-3 h-3" />
                        </button>
                        <span className="w-8 text-center text-[13px]">
                          {item.quantity}
                        </span>
                        <button
                          type="button"
                          onClick={() =>
                            updateQuantity(
                              item.productId,
                              item.quantity + 1,
                              item.variantName
                            )
                          }
                          disabled={item.quantity >= MAX_CART_ITEM_QUANTITY}
                          className="w-7 h-7 flex items-center justify-center text-[#333333] hover:bg-[#F4F4F4] disabled:opacity-35 cursor-pointer"
                          aria-label="Aumentar cantidad"
                        >
                          <Plus className="w-3 h-3" />
                        </button>
                      </div>

                      <p className="text-[14.5px] font-semibold text-[#141414]">
                        {formatARS(item.unitPrice * item.quantity)}
                      </p>
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>

        {/* Footer de checkout */}
        {items.length > 0 && (
          <div className="p-6 border-t border-[#EAEAEA] bg-white space-y-4">
            <div className="flex items-center justify-between text-[15px]">
              <span className="text-[#555555]">Subtotal</span>
              <span className="font-bold text-[18px] text-[#141414]">
                {formatARS(subtotal)}
              </span>
            </div>
            <p className="text-[12px] text-[#777777]">
              {siteConfig.commerce.installmentsText} · Envíos a todo el país.
            </p>

            <a
              href={buildWhatsAppUrl(whatsappCheckoutMessage)}
              target="_blank"
              rel="noopener noreferrer"
              className="block w-full text-center bg-[#141414] hover:bg-[#2F2F2F] text-white text-[14px] font-medium py-3.5 transition-colors"
            >
              Finalizar pedido por WhatsApp
            </a>

            <button
              type="button"
              onClick={clearCart}
              className="w-full text-[12.5px] text-[#777777] hover:text-[#141414] transition-colors cursor-pointer"
            >
              Vaciar carrito
            </button>
          </div>
        )}
      </aside>
    </div>
  );
}
