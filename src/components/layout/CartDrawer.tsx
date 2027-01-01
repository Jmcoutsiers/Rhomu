"use client";

import { useEffect, useState } from "react";
import Image from "next/image";
import { X, Plus, Minus, Trash2, ShoppingBag } from "lucide-react";
import { MAX_CART_ITEM_QUANTITY, useCart } from "@/context/cart-context";
import { siteConfig } from "@/config/site";
import { buildWhatsAppUrl, formatARSDisplay } from "@/lib/format";
import { TransitionLink } from "@/components/motion/TransitionLink";
import { WhatsAppIcon } from "./SocialIcons";

const DRAWER_TRANSITION_MS = 260;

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

  const [mounted, setMounted] = useState(false);
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    if (isOpen) {
      setMounted(true);
      let raf2 = 0;
      const raf1 = requestAnimationFrame(() => {
        raf2 = requestAnimationFrame(() => setVisible(true));
      });
      return () => {
        cancelAnimationFrame(raf1);
        cancelAnimationFrame(raf2);
      };
    }

    setVisible(false);
    const timer = setTimeout(() => setMounted(false), DRAWER_TRANSITION_MS);
    return () => clearTimeout(timer);
  }, [isOpen]);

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

  if (!mounted) return null;

  const whatsappCheckoutMessage = [
    `Hola ${siteConfig.brand.name}! Quiero confirmar mi pedido:`,
    ...items.map(
      (i) =>
        `• ${i.quantity}x ${i.name}${i.variantName ? ` (${i.variantName})` : ""} — ${formatARSDisplay(i.unitPrice * i.quantity)}`
    ),
    `Subtotal: ${formatARSDisplay(subtotal)}`,
  ].join("\n");

  return (
    <div
      className={`fixed inset-0 z-50 flex justify-end transition-opacity duration-[260ms] ease-[cubic-bezier(0.22,1,0.36,1)] ${
        visible
          ? "bg-black/45 dark:bg-black/70 opacity-100 pointer-events-auto"
          : "bg-black/45 dark:bg-black/70 opacity-0 pointer-events-none"
      }`}
      onClick={closeCart}
    >
      <aside
        className={`w-full max-w-[420px] bg-white dark:bg-[#161615] dark:border-l dark:border-[#282725] h-full flex flex-col shadow-2xl transition-transform duration-[260ms] ease-[cubic-bezier(0.22,1,0.36,1)] ${
          visible ? "translate-x-0" : "translate-x-full"
        }`}
        onClick={(e) => e.stopPropagation()}
        aria-label="Carrito de compras"
      >
        {/* Header */}
        <div className="px-6 py-5 border-b border-[#EAEAEA] dark:border-[#262523] flex items-center justify-between">
          <h2 className="font-editorial text-[26px] text-[#141414] dark:text-[#F2EFE9]">
            Tu carrito
          </h2>
          <button
            type="button"
            onClick={closeCart}
            className="btn-press p-1.5 text-[#555555] dark:text-[#A6A199] hover:text-black dark:hover:text-white cursor-pointer"
            aria-label="Cerrar carrito"
          >
            <X className="w-5 h-5" strokeWidth={1.5} />
          </button>
        </div>

        {/* Lista de items */}
        <div className="flex-1 overflow-y-auto px-6 py-4">
          {items.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center py-12">
              <ShoppingBag
                className="w-10 h-10 text-[#BDBDBD] dark:text-[#54514C] mb-3"
                strokeWidth={1.2}
              />
              <p className="font-editorial text-[24px] text-[#222222] dark:text-[#F2EFE9]">
                Tu carrito está vacío
              </p>
              <p className="text-[13.5px] text-[#666666] dark:text-[#9E9990] mt-1 mb-6 max-w-[260px]">
                Explorá nuestra colección de piezas diseñadas y fabricadas en
                nuestro taller.
              </p>
              <TransitionLink
                href="/productos"
                onClick={closeCart}
                className="btn-press bg-[#3D3D3D] hover:bg-[#141414] dark:bg-[#F2EFE9] dark:hover:bg-white text-white dark:text-[#141414] text-[13.5px] px-6 py-2.5"
              >
                Explorar colección
              </TransitionLink>
            </div>
          ) : (
            <ul className="divide-y divide-[#EEEEEE] dark:divide-[#262523]">
              {items.map((item) => (
                <li
                  key={`${item.productId}-${item.variantName ?? "default"}`}
                  className="py-4 flex gap-4"
                >
                  <div className="relative w-20 h-20 bg-[#EFEFEF] dark:bg-[#1F1E1C] ring-1 ring-inset ring-black/[0.06] dark:ring-white/[0.08] shrink-0 overflow-hidden">
                    {item.image ? (
                      item.darkImage ? (
                        <>
                          <Image
                            src={item.image}
                            alt={item.name}
                            fill
                            sizes="80px"
                            className="object-cover theme-only-light"
                          />
                          <Image
                            src={item.darkImage}
                            alt={`${item.name} — vista oscura`}
                            fill
                            sizes="80px"
                            className="object-cover transition-opacity duration-300 theme-only-dark"
                          />
                        </>
                      ) : (
                        <Image
                          src={item.image}
                          alt={item.name}
                          fill
                          sizes="80px"
                          className="object-cover"
                        />
                      )
                    ) : (
                      <div className="w-full h-full flex items-center justify-center bg-[#F4F2EE] dark:bg-[#1D1C1A] font-editorial text-[14px] text-[#7A756C] dark:text-[#9E9990]">
                        rhomu
                      </div>
                    )}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-start justify-between gap-2">
                      <TransitionLink
                        href={`/productos/${item.slug}`}
                        onClick={closeCart}
                        className="text-[14.5px] text-[#222222] dark:text-[#F2EFE9] hover:underline underline-offset-4 truncate"
                      >
                        {item.name}
                      </TransitionLink>
                      <button
                        type="button"
                        onClick={() =>
                          removeItem(item.productId, item.variantName)
                        }
                        className="btn-press p-0.5 text-[#888888] dark:text-[#847F77] hover:text-[#141414] dark:hover:text-white cursor-pointer"
                        aria-label={`Quitar ${item.name}`}
                      >
                        <Trash2 className="w-4 h-4" strokeWidth={1.5} />
                      </button>
                    </div>

                    {item.variantName && (
                      <p className="text-[12px] text-[#777777] dark:text-[#9E9990] mt-0.5">
                        {item.variantName}
                      </p>
                    )}

                    <div className="mt-3 flex items-center justify-between">
                      <div className="inline-flex items-center border border-[#DCDCDC] dark:border-[#34322F]">
                        <button
                          type="button"
                          onClick={() =>
                            updateQuantity(
                              item.productId,
                              item.quantity - 1,
                              item.variantName
                            )
                          }
                          className="btn-press w-7 h-7 flex items-center justify-center text-[#333333] dark:text-[#D4D0C8] hover:bg-[#F4F4F4] dark:hover:bg-[#262523] cursor-pointer"
                          aria-label="Disminuir cantidad"
                        >
                          <Minus className="w-3 h-3" />
                        </button>
                        <span className="w-8 text-center text-[13px] text-[#1c1c1c] dark:text-[#F2EFE9] tabular-nums">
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
                          className="btn-press w-7 h-7 flex items-center justify-center text-[#333333] dark:text-[#D4D0C8] hover:bg-[#F4F4F4] dark:hover:bg-[#262523] disabled:opacity-35 cursor-pointer"
                          aria-label="Aumentar cantidad"
                        >
                          <Plus className="w-3 h-3" />
                        </button>
                      </div>

                      <p className="text-[14.5px] font-semibold text-[#141414] dark:text-[#F2EFE9] tabular-nums">
                        {formatARSDisplay(item.unitPrice * item.quantity)}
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
          <div className="p-6 border-t border-[#EAEAEA] dark:border-[#262523] bg-white dark:bg-[#161615] space-y-4">
            <div className="flex items-center justify-between text-[15px]">
              <span className="text-[#555555] dark:text-[#A6A199]">
                Subtotal
              </span>
              <span className="font-bold text-[18px] text-[#141414] dark:text-[#F2EFE9] tabular-nums">
                {formatARSDisplay(subtotal)}
              </span>
            </div>

            <a
              href={buildWhatsAppUrl(whatsappCheckoutMessage)}
              target="_blank"
              rel="noopener noreferrer"
              className="btn-press inline-flex items-center justify-center gap-2 w-full text-center bg-[#141414] hover:bg-[#2F2F2F] dark:bg-[#F2EFE9] dark:hover:bg-white text-white dark:text-[#141414] text-[14px] font-medium py-3.5 px-4"
            >
              <WhatsAppIcon className="w-[18px] h-[18px] shrink-0" />
              <span>Finalizar pedido por WhatsApp</span>
            </a>

            <button
              type="button"
              onClick={clearCart}
              className="w-full text-[12.5px] text-[#777777] dark:text-[#9E9990] hover:text-[#141414] dark:hover:text-white transition-colors cursor-pointer"
            >
              Vaciar carrito
            </button>
          </div>
        )}
      </aside>
    </div>
  );
}
