"use client";

import { useState, useRef, useEffect } from "react";
import type { MouseEvent as ReactMouseEvent } from "react";
import {
  Search,
  ShoppingCart,
  ChevronDown,
  Menu,
  X,
  Moon,
  Sun,
} from "lucide-react";
import { siteConfig } from "@/config/site";
import { useCart } from "@/context/cart-context";
import { useTheme } from "@/context/theme-context";
import { TransitionLink } from "@/components/motion/TransitionLink";
import { BrandLogo } from "./BrandLogo";
import { SearchModal } from "./SearchModal";

interface NavItem {
  label: string;
  href: string;
}

interface HeaderProps {
  categories?: NavItem[];
}

export function Header({ categories }: HeaderProps) {
  const rawNavCategories: readonly NavItem[] =
    categories && categories.length > 0
      ? categories
      : siteConfig.navigation.categories;

  // Deduplicar por href para evitar claves/enlaces repetidos (ej. Estrenos/Populares en modo mock)
  const navCategories: NavItem[] = [];
  const seenNavHrefs = new Set<string>();
  for (const item of rawNavCategories) {
    if (!seenNavHrefs.has(item.href)) {
      seenNavHrefs.add(item.href);
      navCategories.push(item);
    }
  }

  const fixedProductHrefs = new Set([
    "/productos",
    "/productos?coleccion=estrenos",
    "/productos?coleccion=populares",
    "/contacto#personalizado",
  ]);
  const extraProductCategories = navCategories.filter(
    (item) => !fixedProductHrefs.has(item.href)
  );

  const productsMenu: NavItem[] = [
    { label: "Ver toda la colección", href: "/productos" },
    { label: "Estrenos", href: "/productos?coleccion=estrenos" },
    { label: "Populares", href: "/productos?coleccion=populares" },
    ...extraProductCategories,
    { label: "Diseño personalizado", href: "/contacto#personalizado" },
  ];
  const { totalItems, openCart } = useCart();
  const { isDark, toggleTheme } = useTheme();
  const [searchOpen, setSearchOpen] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [openDropdown, setOpenDropdown] = useState<
    "categories" | "products" | null
  >(null);
  const [badgePopKey, setBadgePopKey] = useState(0);
  const prevTotalItemsRef = useRef(totalItems);

  const navRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (totalItems > prevTotalItemsRef.current) {
      setBadgePopKey((k) => k + 1);
    }
    prevTotalItemsRef.current = totalItems;
  }, [totalItems]);

  useEffect(() => {
    function handleOutsideClick(event: MouseEvent) {
      if (navRef.current && !navRef.current.contains(event.target as Node)) {
        setOpenDropdown(null);
      }
    }
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpenDropdown(null);
        setMobileMenuOpen(false);
      }
    }
    document.addEventListener("mousedown", handleOutsideClick);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handleOutsideClick);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, []);

  const handleToggleTheme = (e: ReactMouseEvent<HTMLButtonElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    toggleTheme({
      x: rect.left + rect.width / 2,
      y: rect.top + rect.height / 2,
    });
  };

  return (
    <>
      <header className="sticky top-0 z-40 bg-white/95 dark:bg-[#141414]/95 backdrop-blur-sm border-b border-[#EAEAEA] dark:border-[#262523] transition-colors duration-300">
        {/* Fila superior: Búsqueda | Logo | Modo oscuro + Carrito */}
        <div className="container-site h-[68px] sm:h-[82px] grid grid-cols-[1fr_auto_1fr] items-center gap-2">
          <div className="flex items-center gap-1.5 sm:gap-3">
            <button
              type="button"
              onClick={() => setMobileMenuOpen((prev) => !prev)}
              className="btn-press md:hidden p-2 -ml-2 text-[#222222] dark:text-[#F2EFE9] hover:opacity-70 cursor-pointer"
              aria-label={mobileMenuOpen ? "Cerrar menú" : "Abrir menú"}
              aria-expanded={mobileMenuOpen}
            >
              {mobileMenuOpen ? (
                <X className="w-5 h-5" strokeWidth={1.4} />
              ) : (
                <Menu className="w-5 h-5" strokeWidth={1.4} />
              )}
            </button>
            <button
              type="button"
              onClick={() => setSearchOpen(true)}
              className="btn-press p-2 text-[#222222] dark:text-[#F2EFE9] hover:opacity-65 cursor-pointer"
              aria-label="Buscar piezas"
            >
              <Search className="w-[20px] h-[20px]" strokeWidth={1.35} />
            </button>
          </div>

          <div className="flex justify-center shrink-0">
            <BrandLogo />
          </div>

          <div className="flex items-center justify-end gap-1 sm:gap-2.5">
            <button
              type="button"
              onClick={handleToggleTheme}
              className="btn-press relative w-9 h-9 inline-flex items-center justify-center text-[#222222] dark:text-[#F2EFE9] hover:opacity-70 cursor-pointer"
              aria-label={
                isDark ? "Cambiar a modo claro" : "Cambiar a modo oscuro"
              }
              title={isDark ? "Modo claro" : "Modo oscuro"}
            >
              <Moon
                className="w-[19px] h-[19px] absolute transition-[opacity,transform] duration-300 ease-[cubic-bezier(0.22,1,0.36,1)] opacity-100 rotate-0 scale-100 dark:opacity-0 dark:-rotate-90 dark:scale-75"
                strokeWidth={1.35}
                aria-hidden="true"
              />
              <Sun
                className="w-[20px] h-[20px] absolute transition-[opacity,transform] duration-300 ease-[cubic-bezier(0.22,1,0.36,1)] opacity-0 rotate-90 scale-75 dark:opacity-100 dark:rotate-0 dark:scale-100"
                strokeWidth={1.35}
                aria-hidden="true"
              />
            </button>

            <button
              type="button"
              onClick={openCart}
              className="btn-press relative p-2 -mr-2 sm:mr-0 text-[#222222] dark:text-[#F2EFE9] hover:opacity-65 cursor-pointer"
              aria-label={`Abrir carrito (${totalItems} productos)`}
            >
              <ShoppingCart className="w-[21px] h-[21px]" strokeWidth={1.35} />
              {totalItems > 0 && (
                <span
                  key={badgePopKey}
                  className="animate-badge-pop absolute -top-0.5 -right-1 min-w-[18px] h-[18px] px-1 rounded-full bg-[#141414] dark:bg-[#F2EFE9] text-white dark:text-[#141414] text-[10px] font-medium flex items-center justify-center leading-none tabular-nums"
                >
                  {totalItems}
                </span>
              )}
            </button>
          </div>
        </div>

        {/* Fila de navegación desktop */}
        <div
          ref={navRef}
          className="hidden md:block border-t border-[#F0F0F0] dark:border-[#22211F] bg-white/95 dark:bg-[#141414]/95 transition-colors duration-300"
        >
          <nav
            aria-label="Navegación principal"
            className="container-site h-[46px] flex items-center gap-8 text-[14px] text-[#333333] dark:text-[#D4D0C8]"
          >
            {/* Dropdown Categorías */}
            <div className="relative">
              <button
                type="button"
                onClick={() =>
                  setOpenDropdown((prev) =>
                    prev === "categories" ? null : "categories"
                  )
                }
                className="nav-underline inline-flex items-center gap-1.5 py-2 hover:text-black dark:hover:text-white transition-colors cursor-pointer"
                aria-expanded={openDropdown === "categories"}
              >
                <span>Categorías</span>
                <ChevronDown
                  className={`w-3.5 h-3.5 transition-transform duration-200 ease-[cubic-bezier(0.22,1,0.36,1)] ${
                    openDropdown === "categories" ? "rotate-180" : ""
                  }`}
                  strokeWidth={1.5}
                />
              </button>

              <div
                className={`absolute left-0 top-full mt-1 w-52 bg-white dark:bg-[#1B1A19] border border-[#EAEAEA] dark:border-[#2D2C29] shadow-lg py-2 z-50 origin-top-left transition-[opacity,transform] duration-200 ease-[cubic-bezier(0.22,1,0.36,1)] ${
                  openDropdown === "categories"
                    ? "opacity-100 translate-y-0 scale-100 pointer-events-auto"
                    : "opacity-0 -translate-y-1.5 scale-[0.98] pointer-events-none"
                }`}
                aria-hidden={openDropdown !== "categories"}
              >
                {navCategories.map((item) => (
                  <TransitionLink
                    key={item.href}
                    href={item.href}
                    tabIndex={openDropdown === "categories" ? 0 : -1}
                    onClick={() => setOpenDropdown(null)}
                    className="group block px-4 py-2 text-[13.5px] text-[#333333] dark:text-[#D4D0C8] hover:bg-[#F7F7F7] dark:hover:bg-[#262523] hover:text-black dark:hover:text-white transition-colors duration-150"
                  >
                    <span className="inline-block transition-transform duration-150 ease-out group-hover:translate-x-1">
                      {item.label}
                    </span>
                  </TransitionLink>
                ))}
              </div>
            </div>

            <TransitionLink
              href="/"
              className="nav-underline py-2 hover:text-black dark:hover:text-white transition-colors"
            >
              Inicio
            </TransitionLink>

            {/* Dropdown Productos */}
            <div className="relative">
              <button
                type="button"
                onClick={() =>
                  setOpenDropdown((prev) =>
                    prev === "products" ? null : "products"
                  )
                }
                className="nav-underline inline-flex items-center gap-1.5 py-2 hover:text-black dark:hover:text-white transition-colors cursor-pointer"
                aria-expanded={openDropdown === "products"}
              >
                <span>Productos</span>
                <ChevronDown
                  className={`w-3.5 h-3.5 transition-transform duration-200 ease-[cubic-bezier(0.22,1,0.36,1)] ${
                    openDropdown === "products" ? "rotate-180" : ""
                  }`}
                  strokeWidth={1.5}
                />
              </button>

              <div
                className={`absolute left-0 top-full mt-1 w-56 bg-white dark:bg-[#1B1A19] border border-[#EAEAEA] dark:border-[#2D2C29] shadow-lg py-2 z-50 origin-top-left transition-[opacity,transform] duration-200 ease-[cubic-bezier(0.22,1,0.36,1)] ${
                  openDropdown === "products"
                    ? "opacity-100 translate-y-0 scale-100 pointer-events-auto"
                    : "opacity-0 -translate-y-1.5 scale-[0.98] pointer-events-none"
                }`}
                aria-hidden={openDropdown !== "products"}
              >
                {productsMenu.map((item) => (
                  <TransitionLink
                    key={item.href}
                    href={item.href}
                    tabIndex={openDropdown === "products" ? 0 : -1}
                    onClick={() => setOpenDropdown(null)}
                    className="group block px-4 py-2 text-[13.5px] text-[#333333] dark:text-[#D4D0C8] hover:bg-[#F7F7F7] dark:hover:bg-[#262523] hover:text-black dark:hover:text-white transition-colors duration-150"
                  >
                    <span className="inline-block transition-transform duration-150 ease-out group-hover:translate-x-1">
                      {item.label}
                    </span>
                  </TransitionLink>
                ))}
              </div>
            </div>

            <TransitionLink
              href="/contacto"
              className="nav-underline py-2 hover:text-black dark:hover:text-white transition-colors"
            >
              Contacto
            </TransitionLink>
          </nav>
        </div>

        {/* Menú móvil desplegable con transición GPU */}
        <div
          className={`md:hidden fixed inset-0 top-[68px] sm:top-[82px] bg-black/35 dark:bg-black/65 z-30 transition-opacity duration-200 ${
            mobileMenuOpen
              ? "opacity-100 pointer-events-auto"
              : "opacity-0 pointer-events-none"
          }`}
          onClick={() => setMobileMenuOpen(false)}
          aria-hidden="true"
        />
        <div
          className={`md:hidden absolute left-0 right-0 top-full z-40 border-t border-[#EAEAEA] dark:border-[#2E2C29] bg-white dark:bg-[#161514] shadow-xl dark:shadow-black/60 px-5 py-4 space-y-4 transition-[opacity,transform] duration-[220ms] ease-[cubic-bezier(0.22,1,0.36,1)] ${
            mobileMenuOpen
              ? "opacity-100 translate-y-0 pointer-events-auto"
              : "opacity-0 -translate-y-2 pointer-events-none"
          }`}
          aria-hidden={!mobileMenuOpen}
        >
          <div className="flex flex-col space-y-2.5 text-[15px] text-[#222222] dark:text-[#F2EFE9]">
            <TransitionLink
              href="/"
              tabIndex={mobileMenuOpen ? 0 : -1}
              onClick={() => setMobileMenuOpen(false)}
              className="py-1"
            >
              Inicio
            </TransitionLink>
            <TransitionLink
              href="/productos"
              tabIndex={mobileMenuOpen ? 0 : -1}
              onClick={() => setMobileMenuOpen(false)}
              className="py-1"
            >
              Todos los productos
            </TransitionLink>
            <div className="pl-3 border-l border-[#E5E5E5] dark:border-[#2E2D2A] flex flex-col space-y-2 text-[14px] text-[#555555] dark:text-[#A6A199]">
              <TransitionLink
                href="/productos?coleccion=estrenos"
                tabIndex={mobileMenuOpen ? 0 : -1}
                onClick={() => setMobileMenuOpen(false)}
              >
                Estrenos
              </TransitionLink>
              <TransitionLink
                href="/productos?coleccion=populares"
                tabIndex={mobileMenuOpen ? 0 : -1}
                onClick={() => setMobileMenuOpen(false)}
              >
                Populares
              </TransitionLink>
              {extraProductCategories.map((item) => (
                <TransitionLink
                  key={item.href}
                  href={item.href}
                  tabIndex={mobileMenuOpen ? 0 : -1}
                  onClick={() => setMobileMenuOpen(false)}
                >
                  {item.label}
                </TransitionLink>
              ))}
            </div>
            <TransitionLink
              href="/contacto"
              tabIndex={mobileMenuOpen ? 0 : -1}
              onClick={() => setMobileMenuOpen(false)}
              className="py-1"
            >
              Contacto y diseño personalizado
            </TransitionLink>
          </div>
        </div>
      </header>

      <SearchModal open={searchOpen} onClose={() => setSearchOpen(false)} />
    </>
  );
}
