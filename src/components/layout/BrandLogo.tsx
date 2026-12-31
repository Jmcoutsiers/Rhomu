import Image from "next/image";
import Link from "next/link";
import { siteConfig } from "@/config/site";

interface BrandLogoProps {
  compact?: boolean;
}

export function BrandLogo({ compact = false }: BrandLogoProps) {
  return (
    <Link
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
        className={`w-auto object-contain transition-all duration-300 group-hover:opacity-80 dark:invert dark:brightness-95 ${
          compact ? "h-7" : "h-7 sm:h-9 md:h-10"
        }`}
      />
    </Link>
  );
}
