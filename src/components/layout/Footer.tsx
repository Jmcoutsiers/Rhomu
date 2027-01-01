import { TransitionLink } from "@/components/motion/TransitionLink";
import { siteConfig } from "@/config/site";
import { BrandLogo } from "./BrandLogo";
import { InstagramIcon, PinterestIcon, TikTokIcon } from "./SocialIcons";

const FOOTER_SOCIALS = [
  {
    name: "Instagram",
    handle: siteConfig.social.instagramHandle,
    href: siteConfig.social.instagram,
    Icon: InstagramIcon,
  },
  {
    name: "TikTok",
    handle: siteConfig.social.tiktokHandle,
    href: siteConfig.social.tiktok,
    Icon: TikTokIcon,
  },
  {
    name: "Pinterest",
    handle: siteConfig.social.pinterestHandle,
    href: siteConfig.social.pinterest,
    Icon: PinterestIcon,
  },
] as const;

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
          <div className="flex flex-wrap items-center gap-x-5 gap-y-2.5 pt-1">
            {FOOTER_SOCIALS.map(({ name, handle, href, Icon }) => (
              <a
                key={name}
                href={href}
                target="_blank"
                rel="noopener noreferrer"
                aria-label={`${name} (${handle})`}
                className="inline-flex items-center gap-1.5 text-[13px] text-[#555555] dark:text-[#A6A199] hover:text-black dark:hover:text-white transition-colors"
              >
                <Icon className="w-[15px] h-[15px] shrink-0" />
                <span>{handle}</span>
              </a>
            ))}
          </div>
        </div>

        <div className="md:col-span-3 space-y-3">
          <h3 className="text-[12px] uppercase tracking-[0.12em] text-[#141414] dark:text-[#F2EFE9] font-medium">
            Tienda
          </h3>
          <ul className="space-y-2 text-[13.5px] text-[#555555] dark:text-[#A6A199]">
            <li>
              <TransitionLink
                href="/productos"
                className="inline-block hover:text-black dark:hover:text-white hover:translate-x-0.5 transition-[color,transform] duration-150"
              >
                Ver toda la colección
              </TransitionLink>
            </li>
            {navCategories.map((cat) => (
              <li key={cat.href}>
                <TransitionLink
                  href={cat.href}
                  className="inline-block hover:text-black dark:hover:text-white hover:translate-x-0.5 transition-[color,transform] duration-150"
                >
                  {cat.label}
                </TransitionLink>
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
              <TransitionLink
                href="/contacto#personalizado"
                className="inline-block hover:text-black dark:hover:text-white hover:translate-x-0.5 transition-[color,transform] duration-150"
              >
                Diseño personalizado
              </TransitionLink>
            </li>
            <li>
              <TransitionLink
                href="/contacto"
                className="inline-block hover:text-black dark:hover:text-white hover:translate-x-0.5 transition-[color,transform] duration-150"
              >
                Contacto
              </TransitionLink>
            </li>
            <li>
              <a
                href={`mailto:${siteConfig.brand.email}`}
                className="hover:text-black dark:hover:text-white transition-colors"
              >
                {siteConfig.brand.email}
              </a>
            </li>
            <li>{siteConfig.brand.city}</li>
          </ul>
        </div>
      </div>

      <div className="border-t border-[#F0F0F0] dark:border-[#22211F]">
        <div className="container-site pt-5 pb-20 sm:py-5 flex flex-col sm:flex-row items-center justify-between gap-2 text-[12px] text-[#777777] dark:text-[#847F77]">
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
