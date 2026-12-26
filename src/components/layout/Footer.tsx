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
    <footer className="border-t border-[#EAEAEA] bg-white text-[#333333]">
      <div className="container-site py-14 grid grid-cols-1 md:grid-cols-12 gap-10">
        <div className="md:col-span-5 space-y-4">
          <BrandLogo compact />
          <p className="text-[13.5px] leading-relaxed text-[#666666] max-w-sm">
            {siteConfig.brand.description}
          </p>
        </div>

        <div className="md:col-span-3 space-y-3">
          <h3 className="text-[12px] uppercase tracking-[0.12em] text-[#141414] font-medium">
            Tienda
          </h3>
          <ul className="space-y-2 text-[13.5px] text-[#555555]">
            <li>
              <Link href="/productos" className="hover:text-black transition-colors">
                Ver toda la colección
              </Link>
            </li>
            {navCategories.map((cat) => (
              <li key={cat.href}>
                <Link href={cat.href} className="hover:text-black transition-colors">
                  {cat.label}
                </Link>
              </li>
            ))}
          </ul>
        </div>

        <div className="md:col-span-4 space-y-3">
          <h3 className="text-[12px] uppercase tracking-[0.12em] text-[#141414] font-medium">
            Taller &amp; Contacto
          </h3>
          <ul className="space-y-2 text-[13.5px] text-[#555555]">
            <li>
              <Link
                href="/contacto#personalizado"
                className="hover:text-black transition-colors"
              >
                Diseño personalizado
              </Link>
            </li>
            <li>
              <Link href="/contacto" className="hover:text-black transition-colors">
                Contacto y envíos
              </Link>
            </li>
            <li>{siteConfig.brand.email}</li>
            <li>{siteConfig.brand.city}</li>
          </ul>
        </div>
      </div>

      <div className="border-t border-[#F0F0F0]">
        <div className="container-site py-5 flex flex-col sm:flex-row items-center justify-between gap-2 text-[12px] text-[#777777]">
          <p>
            © {new Date().getFullYear()} {siteConfig.brand.name}. Todos los
            derechos reservados.
          </p>
          <p>Diseño y fabricación propia · Argentina</p>
        </div>
      </div>
    </footer>
  );
}
