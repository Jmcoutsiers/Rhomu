import Image from "next/image";
import { ArrowRight } from "lucide-react";
import { TransitionLink } from "@/components/motion/TransitionLink";

export function HeroSection() {
  return (
    <section className="relative w-full h-[500px] sm:h-[580px] lg:h-[640px] bg-[#120d09] overflow-hidden">
      <div className="hero-parallax-media absolute inset-0">
        <Image
          src="/images/hero/hero-lamp.jpg"
          alt="Luz escultórica — Lámpara impresa en 3D iluminada en estudio"
          fill
          priority
          quality={95}
          sizes="100vw"
          className="object-cover object-center"
        />
      </div>

      {/* Sutil gradiente para garantizar legibilidad tipográfica sin apagar la calidez de la lámpara */}
      <div
        className="absolute inset-0 bg-gradient-to-b from-black/15 via-black/10 to-black/60"
        aria-hidden="true"
      />

      <div className="relative z-10 h-full container-site flex flex-col items-center justify-end pb-14 sm:pb-20 text-center">
        <h1 className="font-editorial text-white text-[44px] sm:text-[68px] lg:text-[84px] leading-[1.03] tracking-[-0.01em] drop-shadow-[0_2px_20px_rgba(0,0,0,0.45)] overflow-hidden pb-1">
          <span className="hero-mask-line">Luz escultórica</span>
        </h1>
        <p className="hero-stagger-1 mt-3.5 text-[14.5px] sm:text-[16px] text-white/95 font-normal drop-shadow-[0_1px_8px_rgba(0,0,0,0.45)]">
          Piezas diseñadas y fabricadas en nuestro taller
        </p>
        <div className="hero-stagger-2 mt-6">
          <TransitionLink
            href="/productos"
            className="btn-press group inline-flex items-center gap-2 bg-[#C44A1C] hover:bg-[#AB3D14] text-white text-[13.5px] sm:text-[14px] font-normal px-6 py-3 rounded-[2px] shadow-sm"
          >
            <span>Explorar colección</span>
            <ArrowRight
              className="w-3.5 h-3.5 transition-transform duration-200 ease-[cubic-bezier(0.22,1,0.36,1)] group-hover:translate-x-1"
              strokeWidth={1.7}
            />
          </TransitionLink>
        </div>
      </div>
    </section>
  );
}
