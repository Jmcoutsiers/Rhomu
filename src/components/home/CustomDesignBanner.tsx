import Image from "next/image";
import Link from "next/link";

export function CustomDesignBanner() {
  return (
    <section className="pb-14 sm:pb-16 bg-white">
      <div className="container-site">
        <Link
          href="/contacto#personalizado"
          className="group relative block bg-[#F4EFE6] overflow-hidden px-6 sm:px-12 py-10 sm:py-14 transition-colors hover:bg-[#EFE9DC]"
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
                className="w-full h-auto object-contain transition-transform duration-700 group-hover:scale-[1.015]"
              />
            </div>

            {/* Tipografía debajo del dibujo sin superposición */}
            <div className="mt-7 sm:mt-9 text-center px-2">
              <h2 className="font-editorial text-[36px] sm:text-[54px] lg:text-[62px] text-[#353431] leading-[1.05]">
                Diseño personalizado
              </h2>
              <p className="mt-3.5 sm:mt-4 text-[13.5px] sm:text-[16px] text-[#2B2A28] max-w-[680px] mx-auto">
                Adaptamos dimensiones, colores o creamos un diseño exclusivo para
                tu espacio o proyecto.
              </p>
            </div>
          </div>
        </Link>
      </div>
    </section>
  );
}
