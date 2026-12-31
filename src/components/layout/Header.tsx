"use client";

import { useState, useRef, useEffect } from "react";
import Link from "next/link";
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
  const navCategories: readonly NavItem[] =
    categories && categories.length > 0
      ? categories
      : siteConfig.navigation.categories;
  const productsMenu: NavItem[] = [
    { label: "Ver toda la colección", href: "/productos" },
    { label: "Estrenos", href: "/productos?coleccion=estrenos" },
    { label: "Populares", href: "/productos?coleccion=populares" },
    ...navCategories,
    { label: "Diseño personalizado", href: "/contacto#personalizado" },
  ];
  const { totalItems, openCart } = useCart();
  const { isDark, toggleTheme } = useTheme();
  const [searchOpen, setSearchOpen] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [openDropdown, setOpenDropdown] = useState<
    "categories" | "products" | null
  >(null);

  const navRef = useRef<HTMLDivElement>(null);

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

  return (
    <>
      <header className="sticky top-0 z-40 bg-white dark:bg-[#141414] border-b border-[#EAEAEA] dark:border-[#262523] transition-colors duration-300">
        {/* Fila superior: Búsqueda | Logo | Modo oscuro + Carrito */}
        <div className="container-site h-[68px] sm:h-[82px] grid grid-cols-[1fr_auto_1fr] items-center gap-2">
          <div className="flex items-center gap-1.5 sm:gap-3">
            <button
              type="button"
              onClick={() => setMobileMenuOpen((prev) => !prev)}
              className="md:hidden p-2 -ml-2 text-[#222222] dark:text-[#F2EFE9] hover:opacity-70 transition-opacity cursor-pointer"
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
              className="p-2 text-[#222222] dark:text-[#F2EFE9] hover:opacity-65 transition-opacity cursor-pointer"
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
              onClick={toggleTheme}
              className="relative p-2 text-[#222222] dark:text-[#F2EFE9] hover:opacity-65 transition-opacity cursor-pointer"
              aria-label={
                isDark ? "Cambiar a modo claro" : "Cambiar a modo oscuro"
              }
              title={isDark ? "Modo claro" : "Modo oscuro"}
            >
              <Moon
                className="w-[19px] h-[19px] block dark:hidden transition-transform duration-300"
                strokeWidth={1.35}
                aria-hidden="true"
              />
              <Sun
                className="w-[20px] h-[20px] hidden dark:block transition-transform duration-300"
                strokeWidth={1.35}
                aria-hidden="true"
              />
            </button>

            <button
              type="button"
              onClick={openCart}
              className="relative p-2 -mr-2 sm:mr-0 text-[#222222] dark:text-[#F2EFE9] hover:opacity-65 transition-opacity cursor-pointer"
              aria-label={`Abrir carrito (${totalItems} productos)`}
            >
              <ShoppingCart className="w-[21px] h-[21px]" strokeWidth={1.35} />
              {totalItems > 0 && (
                <span className="absolute -top-0.5 -right-1 min-w-[18px] h-[18px] px-1 rounded-full bg-[#141414] dark:bg-[#F2EFE9] text-white dark:text-[#141414] text-[10px] font-medium flex items-center justify-center leading-none">
                  {totalItems}
                </span>
              )}
            </button>
          </div>
        </div>

        {/* Fila de navegación desktop */}
        <div
          ref={navRef}
          className="hidden md:block border-t border-[#F0F0F0] dark:border-[#22211F] bg-white dark:bg-[#141414] transition-colors duration-300"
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
                className="inline-flex items-center gap-1.5 py-2 hover:text-black dark:hover:text-white transition-colors cursor-pointer"
                aria-expanded={openDropdown === "categories"}
              >
                <span>Categorías</span>
                <ChevronDown
                  className={`w-3.5 h-3.5 transition-transform duration-200 ${
                    openDropdown === "categories" ? "rotate-180" : ""
                  }`}
                  strokeWidth={1.5}
                />
              </button>

              {openDropdown === "categories" && (
                <div className="absolute left-0 top-full mt-1 w-52 bg-white dark:bg-[#1B1A19] border border-[#EAEAEA] dark:border-[#2D2C29] shadow-lg py-2 z-50">
                  {navCategories.map((item) => (
                    <Link
                      key={item.href}
                      href={item.href}
                      onClick={() => setOpenDropdown(null)}
                      className="block px-4 py-2 text-[13.5px] text-[#333333] dark:text-[#D4D0C8] hover:bg-[#F7F7F7] dark:hover:bg-[#262523] hover:text-black dark:hover:text-white transition-colors"
                    >
                      {item.label}
                    </Link>
                  ))}
                </div>
              )}
            </div>

            <Link
              href="/"
              className="py-2 hover:text-black dark:hover:text-white transition-colors"
            >
              Inicio
            </Link>

            {/* Dropdown Productos */}
            <div className="relative">
              <button
                type="button"
                onClick={() =>
                  setOpenDropdown((prev) =>
                    prev === "products" ? null : "products"
                  )
                }
                className="inline-flex items-center gap-1.5 py-2 hover:text-black dark:hover:text-white transition-colors cursor-pointer"
                aria-expanded={openDropdown === "products"}
              >
                <span>Productos</span>
                <ChevronDown
                  className={`w-3.5 h-3.5 transition-transform duration-200 ${
                    openDropdown === "products" ? "rotate-180" : ""
                  }`}
                  strokeWidth={1.5}
                />
              </button>

              {openDropdown === "products" && (
                <div className="absolute left-0 top-full mt-1 w-56 bg-white dark:bg-[#1B1A19] border border-[#EAEAEA] dark:border-[#2D2C29] shadow-lg py-2 z-50">
                  {productsMenu.map((item) => (
                    <Link
                      key={item.href}
                      href={item.href}
                      onClick={() => setOpenDropdown(null)}
                      className="block px-4 py-2 text-[13.5px] text-[#333333] dark:text-[#D4D0C8] hover:bg-[#F7F7F7] dark:hover:bg-[#262523] hover:text-black dark:hover:text-white transition-colors"
                    >
                      {item.label}
                    </Link>
                  ))}
                </div>
              )}
            </div>

            <Link
              href="/contacto"
              className="py-2 hover:text-black dark:hover:text-white transition-colors"
            >
              Contacto
            </Link>
          </nav>
        </div>

        {/* Menú móvil desplegable */}
        {mobileMenuOpen && (
          <>
            <div
              className="md:hidden fixed inset-0 top-[68px] sm:top-[82px] bg-black/35 dark:bg-black/65 z-30"
              onClick={() => setMobileMenuOpen(false)}
              aria-hidden="true"
            />
            <div className="md:hidden relative z-40 border-t border-[#EAEAEA] dark:border-[#2E2C29] bg-white dark:bg-[#161514] shadow-xl dark:shadow-black/60 px-5 py-4 space-y-4">
              <div className="flex flex-col space-y-2.5 text-[15px] text-[#222222] dark:text-[#F2EFE9]">
                <Link
                  href="/"
                  onClick={() => setMobileMenuOpen(false)}
                  className="py-1"
                >
                  Inicio
                </Link>
                <Link
                  href="/productos"
                  onClick={() => setMobileMenuOpen(false)}
                  className="py-1"
                >
                  Todos los productos
                </Link>
                <div className="pl-3 border-l border-[#E5E5E5] dark:border-[#2E2D2A] flex flex-col space-y-2 text-[14px] text-[#555555] dark:text-[#A6A199]">
                  <Link
                    href="/productos?coleccion=estrenos"
                    onClick={() => setMobileMenuOpen(false)}
                  >
                    Estrenos
                  </Link>
                  <Link
                    href="/productos?coleccion=populares"
                    onClick={() => setMobileMenuOpen(false)}
                  >
                    Populares
                  </Link>
                  {navCategories.map((item) => (
                    <Link
                      key={item.href}
                      href={item.href}
                      onClick={() => setMobileMenuOpen(false)}
                    >
                      {item.label}
                    </Link>
                  ))}
                </div>
                <Link
                  href="/contacto"
                  onClick={() => setMobileMenuOpen(false)}
                  className="py-1"
                >
                  Contacto y diseño personalizado
                </Link>
              </div>
            </div>
          </>
        )}
      </header>

      <SearchModal open={searchOpen} onClose={() => setSearchOpen(false)} />
    </>
  );
}
