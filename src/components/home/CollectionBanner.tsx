import Link from "next/link";
import { siteConfig } from "@/config/site";

export function CollectionBanner() {
  return (
    <section className="w-full bg-[#111111] dark:bg-[#1A1917] dark:border-y dark:border-[#2B2926] text-white py-14 sm:py-16 transition-colors duration-300">
      <div className="container-site flex flex-col sm:flex-row sm:items-center sm:justify-between gap-7">
        <div>
          <p className="text-[12px] sm:text-[13px] tracking-[0.11em] uppercase text-white/85 dark:text-[#C5C0B7]">
            {siteConfig.brand.collectionLabel}
          </p>
          <h2 className="font-editorial text-[42px] sm:text-[54px] leading-[1.08] text-white dark:text-[#F5F2EC] mt-2">
            Piezas destacadas
          </h2>
          <p className="mt-3 text-[14.5px] sm:text-[15.5px] text-white/85 dark:text-[#B5B0A8]">
            Diseño y producción propia
          </p>
        </div>

        <Link
          href="/productos"
          className="inline-flex items-center justify-center bg-white hover:bg-[#ECECEC] dark:bg-[#F2EFE9] dark:hover:bg-white text-[#141414] text-[14px] font-medium px-7 py-3.5 transition-colors self-start sm:self-center shrink-0"
        >
          Ver todo
        </Link>
      </div>
    </section>
  );
}
