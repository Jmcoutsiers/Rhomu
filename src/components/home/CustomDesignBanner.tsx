import type { CSSProperties } from "react";
import Image from "next/image";
import { ArrowRight } from "lucide-react";
import { Reveal } from "@/components/motion/Reveal";
import { TransitionLink } from "@/components/motion/TransitionLink";

export function CustomDesignBanner() {
  return (
    <section className="pb-14 sm:pb-16 bg-white dark:bg-[#111111] transition-colors duration-300">
      <div className="container-site">
        <Reveal variant="fade">
          <TransitionLink
            href="/contacto#personalizado"
            className="group relative block bg-[#F4EFE6] dark:bg-[#1C1A17] dark:border dark:border-[#2C2925] overflow-hidden px-6 sm:px-12 py-10 sm:py-14 transition-colors duration-300 hover:bg-[#EFE9DC] dark:hover:bg-[#23201C]"
          >
            {/* Guías arquitectónicas SVG con trazado animado al entrar en viewport */}
            <svg
              className="pointer-events-none absolute inset-4 sm:inset-6 w-[calc(100%-2rem)] sm:w-[calc(100%-3rem)] h-[calc(100%-2rem)] sm:h-[calc(100%-3rem)] text-[#353431]/25 dark:text-[#F2EFE9]/20"
              viewBox="0 0 1000 520"
              fill="none"
              preserveAspectRatio="none"
              aria-hidden="true"
            >
              {/* Marcas de registro en las 4 esquinas */}
              <path
                d="M1 28 V1 H28"
                stroke="currentColor"
                strokeWidth="1.2"
                vectorEffect="non-scaling-stroke"
                pathLength={1}
                className="svg-draw-path"
                style={{ "--svg-delay": "120ms" } as CSSProperties}
              />
              <path
                d="M972 1 H999 V28"
                stroke="currentColor"
                strokeWidth="1.2"
                vectorEffect="non-scaling-stroke"
                pathLength={1}
                className="svg-draw-path"
                style={{ "--svg-delay": "180ms" } as CSSProperties}
              />
              <path
                d="M1 492 V519 H28"
                stroke="currentColor"
                strokeWidth="1.2"
                vectorEffect="non-scaling-stroke"
                pathLength={1}
                className="svg-draw-path"
                style={{ "--svg-delay": "240ms" } as CSSProperties}
              />
              <path
                d="M972 519 H999 V492"
                stroke="currentColor"
                strokeWidth="1.2"
                vectorEffect="non-scaling-stroke"
                pathLength={1}
                className="svg-draw-path"
                style={{ "--svg-delay": "300ms" } as CSSProperties}
              />
            </svg>

            <div className="relative z-10 w-full max-w-[920px] mx-auto flex flex-col items-center">
              {/* Ilustración editorial de piezas orgánicas separada limpiamente del texto */}
              <Reveal
                variant="clip"
                delay={60}
                className="w-full max-w-[320px] sm:max-w-[420px] lg:max-w-[460px]"
              >
                <Image
                  src="/images/home/diseno-personalizado.webp"
                  alt="Ilustración técnica de luminarias orgánicas impresas en 3D"
                  width={1120}
                  height={952}
                  sizes="(max-width: 640px) 320px, (max-width: 1024px) 420px, 460px"
                  className="w-full h-auto object-contain transition-transform duration-700 ease-[cubic-bezier(0.22,1,0.36,1)] group-hover:scale-[1.02] dark:invert dark:opacity-85"
                />
              </Reveal>

              {/* Línea de cota técnica sutil */}
              <svg
                className="mt-5 w-28 h-3 text-[#353431]/35 dark:text-[#F2EFE9]/25"
                viewBox="0 0 120 12"
                fill="none"
                aria-hidden="true"
              >
                <path
                  d="M2 6 H118"
                  stroke="currentColor"
                  strokeWidth="1"
                  pathLength={1}
                  className="svg-draw-path"
                  style={{ "--svg-delay": "220ms" } as CSSProperties}
                />
                <path
                  d="M2 2 V10 M118 2 V10"
                  stroke="currentColor"
                  strokeWidth="1"
                  pathLength={1}
                  className="svg-draw-path"
                  style={{ "--svg-delay": "340ms" } as CSSProperties}
                />
              </svg>

              {/* Tipografía debajo del dibujo sin superposición */}
              <Reveal delay={120} className="mt-4 sm:mt-6 text-center px-2">
                <h2 className="font-editorial text-[36px] sm:text-[54px] lg:text-[62px] text-[#353431] dark:text-[#F2EFE9] leading-[1.05]">
                  Diseño personalizado
                </h2>
                <p className="mt-3.5 sm:mt-4 text-[13.5px] sm:text-[16px] text-[#2B2A28] dark:text-[#C5C0B7] max-w-[680px] mx-auto">
                  Adaptamos dimensiones, colores o creamos un diseño exclusivo
                  para tu espacio o proyecto.
                </p>
                <span className="mt-5 inline-flex items-center gap-1.5 text-[13.5px] font-medium text-[#1C1C1C] dark:text-[#F2EFE9] border-b border-[#1C1C1C]/35 dark:border-[#F2EFE9]/35 pb-0.5 group-hover:border-[#1C1C1C] dark:group-hover:border-[#F2EFE9] transition-colors">
                  <span>Consultar a medida</span>
                  <ArrowRight
                    className="w-3.5 h-3.5 transition-transform duration-200 ease-[cubic-bezier(0.22,1,0.36,1)] group-hover:translate-x-1"
                    strokeWidth={1.7}
                  />
                </span>
              </Reveal>
            </div>
          </TransitionLink>
        </Reveal>
      </div>
    </section>
  );
}
