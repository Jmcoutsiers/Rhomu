import { ArrowRight } from "lucide-react";
import { siteConfig } from "@/config/site";
import { Reveal } from "@/components/motion/Reveal";
import { TransitionLink } from "@/components/motion/TransitionLink";

export function CollectionBanner() {
  return (
    <section className="w-full bg-[#111111] dark:bg-[#1B1916] dark:border-y dark:border-[#302D29] text-white py-14 sm:py-16 transition-colors duration-300">
      <div className="container-site flex flex-col sm:flex-row sm:items-center sm:justify-between gap-7">
        <Reveal>
          <p className="text-[12px] sm:text-[13px] tracking-[0.11em] uppercase text-white/85 dark:text-[#D8825E]">
            {siteConfig.brand.collectionLabel}
          </p>
          <h2 className="font-editorial text-[42px] sm:text-[54px] leading-[1.08] text-white dark:text-[#F5F2EC] mt-2">
            Piezas destacadas
          </h2>
          <p className="mt-3 text-[14.5px] sm:text-[15.5px] text-white/85 dark:text-[#B5B0A8]">
            Diseño y producción propia
          </p>
        </Reveal>

        <Reveal delay={90} className="self-start sm:self-center shrink-0">
          <TransitionLink
            href="/productos"
            className="btn-press group inline-flex items-center justify-center gap-2 bg-white hover:bg-[#ECECEC] dark:bg-[#F2EFE9] dark:hover:bg-white text-[#141414] text-[14px] font-medium px-7 py-3.5"
          >
            <span>Ver todo</span>
            <ArrowRight
              className="w-3.5 h-3.5 transition-transform duration-200 ease-[cubic-bezier(0.22,1,0.36,1)] group-hover:translate-x-1"
              strokeWidth={1.7}
            />
          </TransitionLink>
        </Reveal>
      </div>
    </section>
  );
}
