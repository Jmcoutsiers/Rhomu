import type { CSSProperties } from "react";
import { siteConfig } from "@/config/site";
import { buildWhatsAppUrl } from "@/lib/format";
import { Reveal } from "@/components/motion/Reveal";
import {
  InstagramIcon,
  PinterestIcon,
  TikTokIcon,
} from "@/components/layout/SocialIcons";

const SOCIAL_LINKS = [
  {
    name: "Instagram",
    href: siteConfig.social.instagram,
    Icon: InstagramIcon,
  },
  {
    name: "TikTok",
    href: siteConfig.social.tiktok,
    Icon: TikTokIcon,
  },
  {
    name: "Pinterest",
    href: siteConfig.social.pinterest,
    Icon: PinterestIcon,
  },
] as const;

export function TrustBadges() {
  return (
    <section className="w-full bg-[#F5F5F5] dark:bg-[#171716] dark:border-t dark:border-[#242321] py-14 sm:py-16 transition-colors duration-300">
      <div className="container-site">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-12 md:gap-8 text-center items-start">
          {/* Columna 1: Fabricación propia */}
          <Reveal delay={0} className="flex flex-col items-center">
            <svg
              className="w-9 h-9 text-[#333333] dark:text-[#E5E1D9]"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.35"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path
                d="M3 9l1.5-5h15L21 9"
                pathLength={1}
                className="svg-draw-path"
                style={{ "--svg-delay": "80ms" } as CSSProperties}
              />
              <path
                d="M3 9a3 3 0 0 0 6 0 3 3 0 0 0 6 0 3 3 0 0 0 6 0"
                pathLength={1}
                className="svg-draw-path"
                style={{ "--svg-delay": "160ms" } as CSSProperties}
              />
              <path
                d="M5 12v8h14v-8"
                pathLength={1}
                className="svg-draw-path"
                style={{ "--svg-delay": "240ms" } as CSSProperties}
              />
              <path
                d="M10 20v-5h4v5"
                pathLength={1}
                className="svg-draw-path"
                style={{ "--svg-delay": "300ms" } as CSSProperties}
              />
            </svg>
            <h3 className="font-editorial text-[34px] sm:text-[38px] text-[#222222] dark:text-[#F2EFE9] leading-[1.12] mt-3.5 max-w-[230px]">
              Fabricación propia
            </h3>
            <p className="text-[13.5px] text-[#444444] dark:text-[#A6A199] mt-2">
              Piezas creadas desde cero
            </p>
          </Reveal>

          {/* Columna 2: Seguinos en nuestras redes sociales */}
          <Reveal delay={85} className="flex flex-col items-center">
            <svg
              className="w-9 h-9 text-[#333333] dark:text-[#E5E1D9]"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.35"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <circle
                cx="12"
                cy="12"
                r="4"
                pathLength={1}
                className="svg-draw-path"
                style={{ "--svg-delay": "160ms" } as CSSProperties}
              />
              <path
                d="M16 8v5a3 3 0 0 0 6 0v-1a10 10 0 1 0-4 8"
                pathLength={1}
                className="svg-draw-path"
                style={{ "--svg-delay": "240ms" } as CSSProperties}
              />
            </svg>
            <h3 className="font-editorial text-[34px] sm:text-[38px] text-[#222222] dark:text-[#F2EFE9] leading-[1.12] mt-3.5 max-w-[330px]">
              Seguinos en nuestras redes sociales
            </h3>
            <div className="mt-3 flex flex-wrap items-center justify-center gap-x-4 gap-y-2">
              {SOCIAL_LINKS.map(({ name, href, Icon }) => (
                <a
                  key={name}
                  href={href}
                  target="_blank"
                  rel="noopener noreferrer"
                  aria-label={`Seguinos en ${name}`}
                  className="inline-flex items-center gap-1.5 text-[13px] text-[#444444] dark:text-[#B5B0A8] hover:text-black dark:hover:text-white transition-colors hover:underline decoration-1 underline-offset-4"
                >
                  <Icon className="w-[15px] h-[15px] shrink-0" />
                  <span>{name}</span>
                </a>
              ))}
            </div>
          </Reveal>

          {/* Columna 3: WhatsApp para diseños personalizados */}
          <Reveal delay={170} className="flex flex-col items-center">
            <a
              href={buildWhatsAppUrl(
                "Hola! Quiero consultar por un diseño personalizado para mi espacio."
              )}
              target="_blank"
              rel="noopener noreferrer"
              className="flex flex-col items-center group"
            >
              <svg
                className="w-9 h-9 text-[#333333] dark:text-[#E5E1D9] group-hover:text-black dark:group-hover:text-white transition-[color,transform] duration-200 group-hover:scale-105"
                viewBox="0 0 32 32"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.5"
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <path
                  d="M16 4.5c-6.35 0-11.5 5.15-11.5 11.5 0 2.08.55 4.03 1.52 5.71L4.6 27.4l5.84-1.39A11.45 11.45 0 0 0 16 27.5c6.35 0 11.5-5.15 11.5-11.5S22.35 4.5 16 4.5Z"
                  pathLength={1}
                  className="svg-draw-path"
                  style={{ "--svg-delay": "220ms" } as CSSProperties}
                />
                <path
                  d="M12.3 11.4c-.25-.55-.52-.56-.76-.57h-.65c-.22 0-.59.08-.9.42-.31.34-1.18 1.15-1.18 2.8s1.21 3.25 1.38 3.47c.17.22 2.34 3.74 5.77 5.09 2.86 1.12 3.44.9 4.06.84.62-.06 2-.82 2.28-1.61.28-.79.28-1.46.2-1.61-.08-.14-.31-.22-.65-.39-.34-.17-2-.99-2.31-1.1-.31-.11-.53-.17-.76.17-.22.34-.87 1.1-1.07 1.32-.2.22-.39.25-.73.08-.34-.17-1.43-.53-2.72-1.68-1-.9-1.68-2-1.88-2.34-.2-.34-.02-.52.15-.69.15-.15.34-.39.5-.59.17-.2.22-.34.34-.56.11-.22.06-.42-.03-.59-.08-.17-.73-1.83-1.03-2.49Z"
                  pathLength={1}
                  className="svg-draw-path"
                  style={{ "--svg-delay": "340ms" } as CSSProperties}
                />
              </svg>
              <h3 className="font-editorial text-[34px] sm:text-[38px] text-[#222222] dark:text-[#F2EFE9] leading-[1.12] mt-3.5 group-hover:underline decoration-1 underline-offset-4">
                WhatsApp
              </h3>
              <p className="text-[13.5px] text-[#444444] dark:text-[#A6A199] mt-2 max-w-[240px]">
                Consultanos por diseños personalizados
              </p>
            </a>
          </Reveal>
        </div>
      </div>
    </section>
  );
}
