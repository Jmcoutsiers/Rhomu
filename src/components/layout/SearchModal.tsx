"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { Search, X } from "lucide-react";
import type { Product } from "@/types/product";
import { formatARS } from "@/lib/format";

interface SearchModalProps {
  open: boolean;
  onClose: () => void;
}

export function SearchModal({ open, onClose }: SearchModalProps) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<Product[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!open) return;

    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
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

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 bg-black/45 backdrop-blur-[1px] flex items-start justify-center pt-16 sm:pt-24 px-4"
      onClick={onClose}
    >
      <div
        className="w-full max-w-xl bg-white shadow-2xl border border-[#EAEAEA] overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-3 px-5 py-4 border-b border-[#EAEAEA]">
          <Search className="w-4 h-4 text-[#666666] shrink-0" strokeWidth={1.6} />
          <input
            type="search"
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Buscar lámparas, veladores, cumulus..."
            className="w-full text-[15px] text-[#1c1c1c] placeholder:text-[#888888] focus:outline-none"
          />
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar búsqueda"
            className="p-1 text-[#555555] hover:text-black cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="max-h-[60vh] overflow-y-auto p-4">
          {loading ? (
            <p className="text-[13.5px] text-[#777777] py-6 text-center">
              Buscando piezas...
            </p>
          ) : results.length === 0 ? (
            <p className="text-[13.5px] text-[#777777] py-6 text-center">
              No encontramos piezas para &ldquo;{query}&rdquo;.
            </p>
          ) : (
            <div className="divide-y divide-[#F1F1F1]">
              {results.map((product) => (
                <Link
                  key={product.id}
                  href={`/productos/${product.slug}`}
                  onClick={onClose}
                  className="flex items-center gap-4 py-3 px-2 hover:bg-[#FAFAFA] transition-colors"
                >
                  <div className="relative w-14 h-14 bg-[#EFEFEF] shrink-0 overflow-hidden">
                    <Image
                      src={product.images[0]}
                      alt={product.name}
                      fill
                      sizes="56px"
                      className="object-cover"
                    />
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="text-[14.5px] text-[#222222] truncate">
                      {product.displayName ?? product.name}
                    </p>
                    <p className="text-[13.5px] font-semibold text-[#141414]">
                      {formatARS(product.price)}
                    </p>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
