import type { CSSProperties } from "react";
import Image from "next/image";
import type { Category } from "@/types/product";
import { TransitionLink } from "@/components/motion/TransitionLink";

interface CategoryGridProps {
  categories: Category[];
}

export function CategoryGrid({ categories }: CategoryGridProps) {
  return (
    <section
      className="py-12 sm:py-14 bg-white dark:bg-[#111111] transition-colors duration-300"
      aria-label="Categorías destacadas"
    >
      <div className="container-site">
        <div
          className={`grid gap-4 sm:gap-6 ${
            categories.length <= 2
              ? "grid-cols-1 sm:grid-cols-2"
              : "grid-cols-2 lg:grid-cols-4"
          }`}
        >
          {categories.map((category, idx) => (
            <div
              key={category.id}
              className="category-enter"
              style={{ "--cat-delay": `${220 + idx * 50}ms` } as CSSProperties}
            >
              <TransitionLink
                href={category.href}
                className="group relative aspect-square overflow-hidden bg-[#2C2A27] block"
              >
                {category.image ? (
                  <Image
                    src={category.image}
                    alt={category.name}
                    fill
                    sizes="(max-width: 1024px) 50vw, 25vw"
                    className="object-cover object-center transition-transform duration-700 ease-[cubic-bezier(0.22,1,0.36,1)] group-hover:scale-105"
                  />
                ) : (
                  <div
                    className="absolute inset-0 bg-gradient-to-br from-[#3A3732] via-[#262421] to-[#171614]"
                    aria-hidden="true"
                  />
                )}
                <div
                  className="absolute inset-0 bg-gradient-to-t from-black/40 via-black/28 to-black/18 group-hover:from-black/50 group-hover:via-black/38 group-hover:to-black/25 transition-colors duration-300"
                  aria-hidden="true"
                />
                <div className="absolute inset-0 flex items-center justify-center p-4">
                  <span className="font-editorial text-white text-[30px] sm:text-[40px] lg:text-[44px] leading-[1.08] text-center drop-shadow-[0_2px_14px_rgba(0,0,0,0.45)] transition-transform duration-500 ease-[cubic-bezier(0.22,1,0.36,1)] group-hover:-translate-y-0.5">
                    {category.displayLines.map((line) => (
                      <span key={line} className="block">
                        {line}
                      </span>
                    ))}
                  </span>
                </div>
              </TransitionLink>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
