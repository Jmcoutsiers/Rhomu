"use client";

import { useMemo, useState } from "react";
import type { Product, ProductSortOption } from "@/types/product";
import { ProductCard } from "./ProductCard";

interface ProductCatalogClientProps {
  initialProducts: Product[];
  initialCategory?: string;
  initialQuery?: string;
}

const CATEGORY_TABS = [
  { slug: "todos", label: "Todos" },
  { slug: "estrenos", label: "Estrenos" },
  { slug: "populares", label: "Populares" },
  { slug: "colgantes", label: "Colgantes" },
  { slug: "mesa-de-luz", label: "Mesa de luz" },
] as const;

export function ProductCatalogClient({
  initialProducts,
  initialCategory = "todos",
  initialQuery = "",
}: ProductCatalogClientProps) {
  const [selectedCategory, setSelectedCategory] = useState(
    initialCategory || "todos"
  );
  const [query, setQuery] = useState(initialQuery);
  const [sort, setSort] = useState<ProductSortOption>("featured");

  const filteredProducts = useMemo(() => {
    let list = [...initialProducts];

    if (selectedCategory !== "todos") {
      list = list.filter((p) =>
        p.categories.includes(selectedCategory as Product["categories"][number])
      );
    }

    if (query.trim()) {
      const norm = query
        .trim()
        .toLowerCase()
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "");
      list = list.filter((p) =>
        `${p.name} ${p.shortDescription}`
          .toLowerCase()
          .normalize("NFD")
          .replace(/[\u0300-\u036f]/g, "")
          .includes(norm)
      );
    }

    switch (sort) {
      case "price-asc":
        list.sort((a, b) => a.price - b.price);
        break;
      case "price-desc":
        list.sort((a, b) => b.price - a.price);
        break;
      case "newest":
        list.sort(
          (a, b) =>
            new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime()
        );
        break;
      default:
        break;
    }

    return list;
  }, [initialProducts, selectedCategory, query, sort]);

  return (
    <div>
      {/* Barra de filtros editorial */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4 pb-8 border-b border-[#EAEAEA]">
        <div className="flex flex-wrap items-center gap-2">
          {CATEGORY_TABS.map((tab) => {
            const active = selectedCategory === tab.slug;
            return (
              <button
                key={tab.slug}
                type="button"
                onClick={() => setSelectedCategory(tab.slug)}
                className={`px-4 py-2 text-[13.5px] transition-colors cursor-pointer ${
                  active
                    ? "bg-[#141414] text-white"
                    : "bg-[#F4F4F4] text-[#333333] hover:bg-[#E7E7E7]"
                }`}
              >
                {tab.label}
              </button>
            );
          })}
        </div>

        <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Filtrar por nombre..."
            className="border border-[#D8D8D8] px-3.5 py-2 text-[13.5px] text-[#1c1c1c] placeholder:text-[#888888] focus:outline-none focus:border-[#141414] sm:w-52"
          />

          <select
            value={sort}
            onChange={(e) => setSort(e.target.value as ProductSortOption)}
            aria-label="Ordenar piezas"
            className="border border-[#D8D8D8] px-3.5 py-2 text-[13.5px] text-[#1c1c1c] bg-white focus:outline-none focus:border-[#141414]"
          >
            <option value="featured">Destacados</option>
            <option value="newest">Más recientes</option>
            <option value="price-asc">Menor precio</option>
            <option value="price-desc">Mayor precio</option>
          </select>
        </div>
      </div>

      {/* Grilla de resultados */}
      {filteredProducts.length === 0 ? (
        <div className="py-20 text-center">
          <p className="font-editorial text-[30px] text-[#222222]">
            No encontramos piezas con ese criterio
          </p>
          <p className="text-[14px] text-[#666666] mt-2">
            Probá quitando los filtros o escribinos para fabricar un diseño a
            medida.
          </p>
          <button
            type="button"
            onClick={() => {
              setSelectedCategory("todos");
              setQuery("");
            }}
            className="mt-6 bg-[#141414] text-white text-[13.5px] px-6 py-2.5 cursor-pointer"
          >
            Ver toda la colección
          </button>
        </div>
      ) : (
        <div className="pt-10 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-x-6 gap-y-11">
          {filteredProducts.map((product) => (
            <ProductCard key={product.id} product={product} />
          ))}
        </div>
      )}
    </div>
  );
}
