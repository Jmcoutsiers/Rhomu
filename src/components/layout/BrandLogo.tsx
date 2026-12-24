import Link from "next/link";
import { siteConfig } from "@/config/site";

interface BrandLogoProps {
  compact?: boolean;
}

export function BrandLogo({ compact = false }: BrandLogoProps) {
  return (
    <Link
      href="/"
      className="inline-flex items-center gap-3 text-[#141414] select-none group"
      aria-label={`${siteConfig.brand.name} — Inicio`}
    >
      {/* Isotipo geométrico escultórico configurable */}
      <svg
        className={compact ? "w-8 h-7" : "w-10 h-8"}
        viewBox="0 0 56 44"
        fill="none"
        aria-hidden="true"
      >
        <path
          d="M4 5C4 3.89543 4.89543 3 6 3H34C42.8366 3 50 10.1634 50 19C50 22.8 48.2 25.5 45.2 25.5C41.2 25.5 39.2 20.5 34.5 20.5H12.5C8.5 20.5 4 17.5 4 13.5V5Z"
          fill="#141414"
        />
        <path
          d="M4 39C4 40.1046 4.89543 41 6 41H22.5C26.5 41 28.5 37 25.5 34C22.5 31 19 30.5 14 30.5H8C5.79086 30.5 4 32.2909 4 34.5V39Z"
          fill="#141414"
        />
        <circle cx="40.5" cy="34.5" r="7.5" fill="#141414" />
        <path
          d="M7 22H38"
          stroke="#141414"
          strokeWidth="1.5"
          strokeLinecap="round"
        />
        <path
          d="M7 16.5C15 16.5 20 20 26 22C20 24 15 27.5 7 27.5"
          stroke="#FFFFFF"
          strokeWidth="1.4"
          fill="none"
        />
        <circle cx="10.5" cy="22" r="2.2" fill="#141414" />
      </svg>

      <span
        className={`font-[family-name:var(--font-brand)] tracking-[0.04em] leading-none text-[#141414] ${
          compact ? "text-[26px]" : "text-[32px] sm:text-[36px]"
        }`}
      >
        {siteConfig.brand.name}
      </span>
    </Link>
  );
}
