import Image from "next/image";
import { siteConfig } from "@/config/site";
import { TransitionLink } from "@/components/motion/TransitionLink";

interface BrandLogoProps {
  compact?: boolean;
}

export function BrandLogo({ compact = false }: BrandLogoProps) {
  return (
    <TransitionLink
      href="/"
      className="inline-flex items-center select-none group"
      aria-label={`${siteConfig.brand.name} — Inicio`}
    >
      <Image
        src="/images/brand/logo-rhomu.png"
        alt={siteConfig.brand.name}
        width={756}
        height={160}
        priority={!compact}
        className={`w-auto object-contain transition-[opacity,transform] duration-200 ease-out group-hover:opacity-75 group-active:scale-[0.985] dark:invert dark:brightness-95 ${
          compact ? "h-7" : "h-7 sm:h-9 md:h-10"
        }`}
      />
    </TransitionLink>
  );
}
