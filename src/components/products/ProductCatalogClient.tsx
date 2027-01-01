"use client";

import { useEffect, useMemo, useState } from "react";
import type { CSSProperties } from "react";
import { flushSync } from "react-dom";
import { X } from "lucide-react";
import type {
  Category,
  Product,
  ProductCollectionFilter,
  ProductSortOption,
} from "@/types/product";
import { siteConfig } from "@/config/site";
import {
  runViewTransition,
  toProductViewTransitionName,
} from "@/lib/view-transitions";
import { ProductCard } from "./ProductCard";

interface ProductCatalogClientProps {
  initialProducts: Product[];
  categories: Category[];
  initialCategory?: string;
  initialSubcategory?: string;
  initialCollection?: ProductCollectionFilter;
  initialQuery?: string;
  initialSort?: ProductSortOption;
}

function normalizeText(value: string): string {
  return value
    .trim()
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "");
}

export function ProductCatalogClient({
  initialProducts,
  categories,
  initialCategory = "todos",
  initialSubcategory = "todas",
  initialCollection = "todas",
  initialQuery = "",
  initialSort = "featured",
}: ProductCatalogClientProps) {
  // Solo mostramos categorías que realmente tienen al menos un producto publicado (cero filtros vacíos)
  const visibleCategories = useMemo(() => {
    const usedSlugs = new Set<string>();
    for (const p of initialProducts) {
      if (p.categorySlug) usedSlugs.add(p.categorySlug);
      for (const c of p.categories) usedSlugs.add(c);
    }
    return categories.filter((c) => usedSlugs.has(c.slug));
  }, [categories, initialProducts]);

  const validInitialCategory =
    initialCategory &&
    initialCategory !== "todos" &&
    visibleCategories.some((c) => c.slug === initialCategory)
      ? initialCategory
      : "todos";

  const [selectedCategory, setSelectedCategory] = useState(validInitialCategory);
  const [selectedSubcategory, setSelectedSubcategory] = useState(
    initialSubcategory || "todas"
  );
  const [selectedCollection, setSelectedCollection] =
    useState<ProductCollectionFilter>(initialCollection);
  const [query, setQuery] = useState(initialQuery);
  const [sort, setSort] = useState<ProductSortOption>(initialSort);

  const applyFilterTransition = (update: () => void) => {
    runViewTransition("filter", () => {
      flushSync(update);
    });
  };

  // Sincronizar estado si cambian los searchParams de navegación (ej. clic en Header mientras se está en /productos)
  useEffect(() => {
    setSelectedCategory(validInitialCategory);
    setSelectedSubcategory(initialSubcategory || "todas");
    setSelectedCollection(initialCollection);
    setQuery(initialQuery);
    setSort(initialSort);
  }, [
    validInitialCategory,
    initialSubcategory,
    initialCollection,
    initialQuery,
    initialSort,
  ]);

  // Subcategorías disponibles solo para la categoría activa y con al menos 1 producto publicado
  const visibleSubcategories = useMemo(() => {
    if (selectedCategory === "todos") return [];
    const activeCat = visibleCategories.find((c) => c.slug === selectedCategory);
    if (!activeCat?.subcategories?.length) return [];

    const usedSubIds = new Set(
      initialProducts
        .filter(
          (p) =>
            p.categorySlug === selectedCategory ||
            p.categories.includes(selectedCategory)
        )
        .map((p) => p.subcategoryId)
        .filter((id): id is string => Boolean(id))
    );

    return activeCat.subcategories.filter((s) => usedSubIds.has(s.id));
  }, [selectedCategory, visibleCategories, initialProducts]);

  // Si cambia la categoría y la subcategoría elegida ya no aplica, resetearla
  useEffect(() => {
    if (
      selectedSubcategory !== "todas" &&
      !visibleSubcategories.some(
        (s) =>
          s.id === selectedSubcategory ||
          normalizeText(s.name) === normalizeText(selectedSubcategory)
      )
    ) {
      setSelectedSubcategory("todas");
    }
  }, [selectedCategory, selectedSubcategory, visibleSubcategories]);

  // Sincronizar filtros activos en la URL sin recargar ni dejar parámetros vacíos
  useEffect(() => {
    const params = new URLSearchParams();
    if (selectedCollection !== "todas") {
      params.set("coleccion", selectedCollection);
    }
    if (selectedCategory !== "todos") {
      params.set("categoria", selectedCategory);
    }
    if (selectedSubcategory !== "todas") {
      params.set("subcategoria", selectedSubcategory);
    }
    if (query.trim()) {
      params.set("q", query.trim());
    }
    if (sort === "newest") {
      params.set("orden", "recientes");
    } else if (sort === "price-asc") {
      params.set("orden", "precio-asc");
    } else if (sort === "price-desc") {
      params.set("orden", "precio-desc");
    }
    const qs = params.toString();
    const nextUrl = qs ? `/productos?${qs}` : "/productos";
    window.history.replaceState(null, "", nextUrl);
  }, [selectedCollection, selectedCategory, selectedSubcategory, query, sort]);

  const filteredProducts = useMemo(() => {
    let list = [...initialProducts];

    if (selectedCollection === "estrenos") {
      list = list.filter((p) => Boolean(p.isNew));
    } else if (selectedCollection === "populares") {
      list = list.filter((p) => Boolean(p.isPopular));
    }

    if (selectedCategory !== "todos") {
      list = list.filter(
        (p) =>
          p.categorySlug === selectedCategory ||
          p.categories.includes(selectedCategory)
      );
    }

    if (selectedSubcategory !== "todas") {
      const targetSub = normalizeText(selectedSubcategory);
      list = list.filter(
        (p) =>
          p.subcategoryId === selectedSubcategory ||
          (p.subcategoryName != null &&
            normalizeText(p.subcategoryName) === targetSub)
      );
    }

    if (query.trim()) {
      const norm = normalizeText(query);
      list = list.filter((p) =>
        normalizeText(
          `${p.name} ${p.shortDescription} ${p.description} ${p.categoryName ?? ""} ${p.subcategoryName ?? ""}`
        ).includes(norm)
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
            new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime()
        );
        break;
      default:
        break;
    }

    return list;
  }, [
    initialProducts,
    selectedCollection,
    selectedCategory,
    selectedSubcategory,
    query,
    sort,
  ]);

  const activeCategoryObj = useMemo(
    () => visibleCategories.find((c) => c.slug === selectedCategory) ?? null,
    [visibleCategories, selectedCategory]
  );

  const heading =
    selectedCollection === "estrenos"
      ? "Estrenos"
      : selectedCollection === "populares"
        ? "Populares"
        : activeCategoryObj
          ? activeCategoryObj.name
          : "Colección completa";

  const subtitle =
    selectedCollection === "estrenos"
      ? "Las últimas piezas diseñadas y fabricadas en nuestro taller."
      : selectedCollection === "populares"
        ? "Las piezas más elegidas de nuestra colección."
        : "Cada pieza se diseña y produce en nuestro taller.";

  return (
    <>
      <section className="bg-[#111111] dark:bg-[#1B1916] dark:border-b dark:border-[#302D29] text-white py-12 sm:py-14 transition-colors duration-300">
        <div className="container-site">
          <p className="text-[12px] tracking-[0.11em] uppercase text-white/80 dark:text-[#D8825E]">
            {siteConfig.brand.collectionLabel}
          </p>
          <h1 className="font-editorial text-[42px] sm:text-[56px] leading-[1.05] text-white dark:text-[#F5F2EC] mt-2 overflow-hidden pb-1">
            <span className="hero-mask-line">{heading}</span>
          </h1>
          <p className="hero-stagger-1 text-[14.5px] text-white/80 dark:text-[#B5B0A8] mt-2.5 max-w-xl">
            {subtitle}
          </p>
        </div>
      </section>

      <section className="py-12 sm:py-14 bg-white dark:bg-[#111111] transition-colors duration-300">
        <div className="container-site">
          {/* Barra de filtros editorial */}
      <div className="flex flex-col gap-4 pb-8 border-b border-[#EAEAEA] dark:border-[#262523]">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() =>
                applyFilterTransition(() => {
                  setSelectedCategory("todos");
                  setSelectedSubcategory("todas");
                  setSelectedCollection("todas");
                })
              }
              className={`btn-press px-4 py-2 text-[13.5px] cursor-pointer ${
                selectedCategory === "todos" && selectedCollection === "todas"
                  ? "bg-[#141414] text-white dark:bg-[#F2EFE9] dark:text-[#141414]"
                  : "bg-[#F4F4F4] text-[#333333] hover:bg-[#E7E7E7] dark:bg-[#1F1E1C] dark:text-[#D4D0C8] dark:hover:bg-[#2A2825]"
              }`}
            >
              Todos
            </button>

            {visibleCategories.map((cat) => {
              const active = selectedCategory === cat.slug;
              return (
                <button
                  key={cat.id}
                  type="button"
                  onClick={() =>
                    applyFilterTransition(() => {
                      setSelectedCategory(cat.slug);
                      setSelectedSubcategory("todas");
                    })
                  }
                  className={`btn-press px-4 py-2 text-[13.5px] cursor-pointer ${
                    active
                      ? "bg-[#141414] text-white dark:bg-[#F2EFE9] dark:text-[#141414]"
                      : "bg-[#F4F4F4] text-[#333333] hover:bg-[#E7E7E7] dark:bg-[#1F1E1C] dark:text-[#D4D0C8] dark:hover:bg-[#2A2825]"
                  }`}
                >
                  {cat.name}
                </button>
              );
            })}

            <span
              className="hidden sm:inline-block h-5 w-px bg-[#DCDCDC] dark:bg-[#33312E] mx-1"
              aria-hidden="true"
            />

            <button
              type="button"
              onClick={() =>
                applyFilterTransition(() =>
                  setSelectedCollection((prev) =>
                    prev === "estrenos" ? "todas" : "estrenos"
                  )
                )
              }
              className={`btn-press px-4 py-2 text-[13.5px] border cursor-pointer ${
                selectedCollection === "estrenos"
                  ? "border-[#C44A1C] bg-[#C44A1C] text-white"
                  : "border-[#DCDCDC] bg-white text-[#333333] hover:border-[#141414] dark:border-[#34322F] dark:bg-[#171615] dark:text-[#D4D0C8] dark:hover:border-[#E8E4DC]"
              }`}
            >
              Estrenos
            </button>

            <button
              type="button"
              onClick={() =>
                applyFilterTransition(() =>
                  setSelectedCollection((prev) =>
                    prev === "populares" ? "todas" : "populares"
                  )
                )
              }
              className={`btn-press px-4 py-2 text-[13.5px] border cursor-pointer ${
                selectedCollection === "populares"
                  ? "border-[#C44A1C] bg-[#C44A1C] text-white"
                  : "border-[#DCDCDC] bg-white text-[#333333] hover:border-[#141414] dark:border-[#34322F] dark:bg-[#171615] dark:text-[#D4D0C8] dark:hover:border-[#E8E4DC]"
              }`}
            >
              Populares
            </button>
          </div>

          <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
            <div className="relative sm:w-52">
              <input
                type="text"
                inputMode="search"
                enterKeyHint="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Filtrar por nombre..."
                className="w-full border border-[#D8D8D8] dark:border-[#34322F] bg-white dark:bg-[#171615] pl-3.5 pr-8 py-2 text-[13.5px] text-[#1c1c1c] dark:text-[#F2EFE9] placeholder:text-[#888888] dark:placeholder:text-[#7D7870] focus:outline-none focus:border-[#141414] dark:focus:border-[#E8E4DC] transition-colors"
              />
              {query && (
                <button
                  type="button"
                  onClick={() => setQuery("")}
                  aria-label="Limpiar búsqueda"
                  className="btn-press absolute right-2 top-1/2 -translate-y-1/2 p-1 text-[#777777] hover:text-[#141414] dark:text-[#9E9990] dark:hover:text-white cursor-pointer"
                >
                  <X className="w-3.5 h-3.5" />
                </button>
              )}
            </div>

            <select
              value={sort}
              onChange={(e) => {
                const nextSort = e.target.value as ProductSortOption;
                applyFilterTransition(() => setSort(nextSort));
              }}
              aria-label="Ordenar piezas"
              className="border border-[#D8D8D8] dark:border-[#34322F] px-3.5 py-2 text-[13.5px] text-[#1c1c1c] dark:text-[#F2EFE9] bg-white dark:bg-[#171615] focus:outline-none focus:border-[#141414] dark:focus:border-[#E8E4DC] transition-colors"
            >
              <option value="featured">Destacados</option>
              <option value="newest">Más recientes</option>
              <option value="price-asc">Menor precio</option>
              <option value="price-desc">Mayor precio</option>
            </select>
          </div>
        </div>

        {/* Subcategorías solo si la categoría elegida tiene subcategorías con productos */}
        {visibleSubcategories.length > 0 && (
          <div className="flex flex-wrap items-center gap-2 pt-1">
            <button
              type="button"
              onClick={() =>
                applyFilterTransition(() => setSelectedSubcategory("todas"))
              }
              className={`btn-press px-3 py-1 text-[12.5px] border cursor-pointer ${
                selectedSubcategory === "todas"
                  ? "border-[#141414] bg-[#141414] text-white dark:border-[#F2EFE9] dark:bg-[#F2EFE9] dark:text-[#141414]"
                  : "border-[#DCDCDC] text-[#555555] hover:border-[#999999] dark:border-[#34322F] dark:text-[#A6A199] dark:hover:border-[#7A756C]"
              }`}
            >
              Todas las subcategorías
            </button>
            {visibleSubcategories.map((sub) => {
              const active =
                selectedSubcategory === sub.id ||
                normalizeText(selectedSubcategory) === normalizeText(sub.name);
              return (
                <button
                  key={sub.id}
                  type="button"
                  onClick={() =>
                    applyFilterTransition(() => setSelectedSubcategory(sub.id))
                  }
                  className={`btn-press px-3 py-1 text-[12.5px] border cursor-pointer ${
                    active
                      ? "border-[#141414] bg-[#141414] text-white dark:border-[#F2EFE9] dark:bg-[#F2EFE9] dark:text-[#141414]"
                      : "border-[#DCDCDC] text-[#555555] hover:border-[#999999] dark:border-[#34322F] dark:text-[#A6A199] dark:hover:border-[#7A756C]"
                  }`}
                >
                  {sub.name}
                </button>
              );
            })}
          </div>
        )}

        <p className="text-[12.5px] text-[#777777] dark:text-[#9E9990]">
          {filteredProducts.length}{" "}
          {filteredProducts.length === 1 ? "pieza" : "piezas"}
          {selectedCollection !== "todas" ||
          selectedCategory !== "todos" ||
          selectedSubcategory !== "todas" ||
          query.trim()
            ? ` de ${initialProducts.length}`
            : " disponibles"}
        </p>
      </div>

      {/* Grilla de resultados */}
      {initialProducts.length === 0 ? (
        <div className="py-20 text-center">
          <p className="font-editorial text-[30px] text-[#222222] dark:text-[#F2EFE9]">
            Catálogo en preparación
          </p>
          <p className="text-[14px] text-[#666666] dark:text-[#9E9990] mt-2">
            Todavía no hay piezas publicadas. Escribinos por WhatsApp para
            consultar modelos disponibles o diseños a medida.
          </p>
        </div>
      ) : filteredProducts.length === 0 ? (
        <div className="py-20 text-center">
          <p className="font-editorial text-[30px] text-[#222222] dark:text-[#F2EFE9]">
            {selectedCollection === "estrenos" &&
            selectedCategory === "todos" &&
            !query.trim()
              ? "Próximamente nuevos estrenos"
              : selectedCollection === "populares" &&
                  selectedCategory === "todos" &&
                  !query.trim()
                ? "Todavía no hay piezas marcadas como populares"
                : "No encontramos piezas con ese criterio"}
          </p>
          <p className="text-[14px] text-[#666666] dark:text-[#9E9990] mt-2">
            {selectedCollection !== "todas" &&
            selectedCategory === "todos" &&
            !query.trim()
              ? "Mientras tanto podés explorar todas las piezas disponibles de nuestro taller."
              : "Probá quitando los filtros o escribinos para fabricar un diseño a medida."}
          </p>
          <button
            type="button"
            onClick={() =>
              applyFilterTransition(() => {
                setSelectedCollection("todas");
                setSelectedCategory("todos");
                setSelectedSubcategory("todas");
                setQuery("");
              })
            }
            className="btn-press mt-6 bg-[#141414] dark:bg-[#F2EFE9] dark:hover:bg-white text-white dark:text-[#141414] text-[13.5px] px-6 py-2.5 cursor-pointer"
          >
            Ver toda la colección
          </button>
        </div>
      ) : (
        <div className="pt-10 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-x-6 gap-y-11">
          {filteredProducts.map((product) => (
            <div
              key={product.id}
              className="vt-catalog-card h-full"
              style={
                {
                  "--vt-card-name": `card-${toProductViewTransitionName(product.id)}`,
                } as CSSProperties
              }
            >
              <ProductCard product={product} />
            </div>
          ))}
        </div>
      )}
        </div>
      </section>
    </>
  );
}
