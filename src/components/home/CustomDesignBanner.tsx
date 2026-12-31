import Image from "next/image";
import Link from "next/link";
import { ArrowRight } from "lucide-react";

export function CustomDesignBanner() {
  return (
    <section className="pb-14 sm:pb-16 bg-white dark:bg-[#111111] transition-colors duration-300">
      <div className="container-site">
        <Link
          href="/contacto#personalizado"
          className="group relative block bg-[#F4EFE6] dark:bg-[#1C1A17] dark:border dark:border-[#2C2925] overflow-hidden px-6 sm:px-12 py-10 sm:py-14 transition-colors duration-300 hover:bg-[#EFE9DC] dark:hover:bg-[#23201C]"
        >
          <div className="w-full max-w-[920px] mx-auto flex flex-col items-center">
            {/* Ilustración editorial de piezas orgánicas separada limpiamente del texto */}
            <div className="w-full max-w-[320px] sm:max-w-[420px] lg:max-w-[460px]">
              <Image
                src="/images/home/diseno-personalizado.webp"
                alt="Ilustración técnica de luminarias orgánicas impresas en 3D"
                width={1120}
                height={952}
                sizes="(max-width: 640px) 320px, (max-width: 1024px) 420px, 460px"
                className="w-full h-auto object-contain transition-all duration-700 group-hover:scale-[1.015] dark:invert dark:opacity-85"
              />
            </div>

            {/* Tipografía debajo del dibujo sin superposición */}
            <div className="mt-7 sm:mt-9 text-center px-2">
              <h2 className="font-editorial text-[36px] sm:text-[54px] lg:text-[62px] text-[#353431] dark:text-[#F2EFE9] leading-[1.05]">
                Diseño personalizado
              </h2>
              <p className="mt-3.5 sm:mt-4 text-[13.5px] sm:text-[16px] text-[#2B2A28] dark:text-[#C5C0B7] max-w-[680px] mx-auto">
                Adaptamos dimensiones, colores o creamos un diseño exclusivo para
                tu espacio o proyecto.
              </p>
              <span className="mt-5 inline-flex items-center gap-1.5 text-[13.5px] font-medium text-[#1C1C1C] dark:text-[#F2EFE9] border-b border-[#1C1C1C]/35 dark:border-[#F2EFE9]/35 pb-0.5 group-hover:border-[#1C1C1C] dark:group-hover:border-[#F2EFE9] transition-colors">
                <span>Consultar a medida</span>
                <ArrowRight
                  className="w-3.5 h-3.5 transition-transform duration-200 group-hover:translate-x-0.5"
                  strokeWidth={1.7}
                />
              </span>
            </div>
          </div>
        </Link>
      </div>
    </section>
  );
}
