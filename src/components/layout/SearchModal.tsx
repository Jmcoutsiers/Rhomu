"use client";

import { useEffect, useState } from "react";
import Image from "next/image";
import { Search, X } from "lucide-react";
import type { Product } from "@/types/product";
import { formatARSDisplay } from "@/lib/format";
import { TransitionLink } from "@/components/motion/TransitionLink";

interface SearchModalProps {
  open: boolean;
  onClose: () => void;
}

const MODAL_TRANSITION_MS = 210;

export function SearchModal({ open, onClose }: SearchModalProps) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<Product[]>([]);
  const [loading, setLoading] = useState(false);
  const [mounted, setMounted] = useState(false);
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    if (open) {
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
    const timer = setTimeout(() => setMounted(false), MODAL_TRANSITION_MS);
    return () => clearTimeout(timer);
  }, [open]);

  useEffect(() => {
    if (!open) return;

    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => {
      document.body.style.overflow = prevOverflow;
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [open, onClose]);

  useEffect(() => {
    if (!open) return;

    const controller = new AbortController();
    const timer = setTimeout(async () => {
      setLoading(true);
      try {
        const params = new URLSearchParams();
        if (query.trim()) params.set("q", query.trim());
        params.set("limit", "6");

        const res = await fetch(`/api/products?${params.toString()}`, {
          signal: controller.signal,
        });
        if (res.ok) {
          const json = await res.json();
          setResults(json.data ?? []);
        }
      } catch {
        // Ignore aborted fetch
      } finally {
        setLoading(false);
      }
    }, 180);

    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [query, open]);

  if (!mounted) return null;

  return (
    <div
      className={`fixed inset-0 z-50 bg-black/45 dark:bg-black/70 backdrop-blur-[2px] flex items-start justify-center pt-16 sm:pt-24 px-4 transition-opacity duration-[210ms] ease-[cubic-bezier(0.22,1,0.36,1)] ${
        visible ? "opacity-100 pointer-events-auto" : "opacity-0 pointer-events-none"
      }`}
      onClick={onClose}
    >
      <div
        className={`w-full max-w-xl bg-white dark:bg-[#171615] shadow-2xl border border-[#EAEAEA] dark:border-[#2C2B28] overflow-hidden transition-[opacity,transform] duration-[210ms] ease-[cubic-bezier(0.22,1,0.36,1)] ${
          visible
            ? "opacity-100 translate-y-0 scale-100"
            : "opacity-0 -translate-y-2.5 scale-[0.985]"
        }`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-3 px-5 py-4 border-b border-[#EAEAEA] dark:border-[#282725]">
          <Search
            className="w-4 h-4 text-[#666666] dark:text-[#9E9990] shrink-0"
            strokeWidth={1.6}
          />
          <input
            type="text"
            inputMode="search"
            enterKeyHint="search"
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Buscar lámparas, veladores, cumulus..."
            className="w-full bg-transparent text-[15px] text-[#1c1c1c] dark:text-[#F2EFE9] placeholder:text-[#888888] dark:placeholder:text-[#7D7870] focus:outline-none"
          />
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar búsqueda"
            className="btn-press p-1 text-[#555555] dark:text-[#A6A199] hover:text-black dark:hover:text-white cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="max-h-[60vh] overflow-y-auto p-4">
          {loading ? (
            <p className="text-[13.5px] text-[#777777] dark:text-[#9E9990] py-6 text-center">
              Buscando piezas...
            </p>
          ) : results.length === 0 ? (
            <p className="text-[13.5px] text-[#777777] dark:text-[#9E9990] py-6 text-center">
              No encontramos piezas para &ldquo;{query}&rdquo;.
            </p>
          ) : (
            <div className="divide-y divide-[#F1F1F1] dark:divide-[#242321]">
              {results.map((product) => (
                <TransitionLink
                  key={product.id}
                  href={`/productos/${product.slug}`}
                  onClick={onClose}
                  className="group flex items-center gap-4 py-3 px-2 hover:bg-[#FAFAFA] dark:hover:bg-[#22211F] transition-colors"
                >
                  <div className="relative w-14 h-14 bg-[#EFEFEF] dark:bg-[#201F1D] ring-1 ring-inset ring-black/[0.06] dark:ring-white/[0.08] shrink-0 overflow-hidden">
                    {product.images[0] ? (
                      product.darkImages?.[0] ? (
                        <>
                          <Image
                            src={product.images[0]}
                            alt={product.name}
                            fill
                            sizes="56px"
                            className="object-cover theme-only-light transition-transform duration-300 ease-out group-hover:scale-105"
                          />
                          <Image
                            src={product.darkImages[0]}
                            alt={`${product.name} — vista oscura`}
                            fill
                            sizes="56px"
                            className="object-cover transition-[opacity,transform] duration-300 ease-out theme-only-dark group-hover:scale-105"
                          />
                        </>
                      ) : (
                        <Image
                          src={product.images[0]}
                          alt={product.name}
                          fill
                          sizes="56px"
                          className="object-cover transition-transform duration-300 ease-out group-hover:scale-105"
                        />
                      )
                    ) : (
                      <div className="w-full h-full flex items-center justify-center bg-[#F4F2EE] dark:bg-[#1D1C1A] font-editorial text-[12px] text-[#7A756C] dark:text-[#9E9990]">
                        rhomu
                      </div>
                    )}
                  </div>
                  <div className="min-w-0 flex-1 transition-transform duration-200 ease-out group-hover:translate-x-0.5">
                    <p className="text-[14.5px] text-[#222222] dark:text-[#F2EFE9] truncate">
                      {product.displayName ?? product.name}
                    </p>
                    <p className="text-[13.5px] font-semibold text-[#141414] dark:text-[#D4D0C8] tabular-nums">
                      {formatARSDisplay(product.price)}
                    </p>
                  </div>
                </TransitionLink>
              ))}
              {query.trim() && (
                <div className="pt-3 text-center">
                  <TransitionLink
                    href={`/productos?q=${encodeURIComponent(query.trim())}`}
                    onClick={onClose}
                    className="text-[13px] font-medium text-[#141414] dark:text-[#F2EFE9] hover:underline underline-offset-4"
                  >
                    Ver todos los resultados para &ldquo;{query.trim()}&rdquo;
                  </TransitionLink>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
