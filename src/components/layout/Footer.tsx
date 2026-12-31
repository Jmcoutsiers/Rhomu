import Link from "next/link";
import { siteConfig } from "@/config/site";
import { BrandLogo } from "./BrandLogo";

interface FooterProps {
  categories?: { label: string; href: string }[];
}

export function Footer({ categories }: FooterProps) {
  const navCategories =
    categories && categories.length > 0
      ? categories
      : siteConfig.navigation.categories;
  return (
    <footer className="border-t border-[#EAEAEA] dark:border-[#262523] bg-white dark:bg-[#141414] text-[#333333] dark:text-[#D4D0C8] transition-colors duration-300">
      <div className="container-site py-14 grid grid-cols-1 md:grid-cols-12 gap-10">
        <div className="md:col-span-5 space-y-4">
          <BrandLogo compact />
          <p className="text-[13.5px] leading-relaxed text-[#666666] dark:text-[#9E9990] max-w-sm">
            {siteConfig.brand.description}
          </p>
          <a
            href={siteConfig.social.instagram}
            target="_blank"
            rel="noopener noreferrer"
            aria-label="Instagram"
            className="inline-flex items-center gap-2 text-[13.5px] text-[#555555] dark:text-[#A6A199] hover:text-black dark:hover:text-white transition-colors"
          >
            <svg
              className="w-[16px] h-[16px]"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <rect width="20" height="20" x="2" y="2" rx="5" ry="5" />
              <path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z" />
              <line x1="17.5" x2="17.51" y1="6.5" y2="6.5" />
            </svg>
            <span>{siteConfig.social.instagramHandle}</span>
          </a>
        </div>

        <div className="md:col-span-3 space-y-3">
          <h3 className="text-[12px] uppercase tracking-[0.12em] text-[#141414] dark:text-[#F2EFE9] font-medium">
            Tienda
          </h3>
          <ul className="space-y-2 text-[13.5px] text-[#555555] dark:text-[#A6A199]">
            <li>
              <Link
                href="/productos"
                className="hover:text-black dark:hover:text-white transition-colors"
              >
                Ver toda la colección
              </Link>
            </li>
            {navCategories.map((cat) => (
              <li key={cat.href}>
                <Link
                  href={cat.href}
                  className="hover:text-black dark:hover:text-white transition-colors"
                >
                  {cat.label}
                </Link>
              </li>
            ))}
          </ul>
        </div>

        <div className="md:col-span-4 space-y-3">
          <h3 className="text-[12px] uppercase tracking-[0.12em] text-[#141414] dark:text-[#F2EFE9] font-medium">
            Taller &amp; Contacto
          </h3>
          <ul className="space-y-2 text-[13.5px] text-[#555555] dark:text-[#A6A199]">
            <li>
              <Link
                href="/contacto#personalizado"
                className="hover:text-black dark:hover:text-white transition-colors"
              >
                Diseño personalizado
              </Link>
            </li>
            <li>
              <Link
                href="/contacto"
                className="hover:text-black dark:hover:text-white transition-colors"
              >
                Contacto
              </Link>
            </li>
            <li>{siteConfig.brand.email}</li>
            <li>{siteConfig.brand.city}</li>
          </ul>
        </div>
      </div>

      <div className="border-t border-[#F0F0F0] dark:border-[#22211F]">
        <div className="container-site py-5 flex flex-col sm:flex-row items-center justify-between gap-2 text-[12px] text-[#777777] dark:text-[#847F77]">
          <p>
            © {new Date().getFullYear()} {siteConfig.brand.name}. Todos los
            derechos reservados.
          </p>
          <p>Diseño y fabricación propia · Córdoba</p>
        </div>
      </div>
    </footer>
  );
}
