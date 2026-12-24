import Image from "next/image";
import Link from "next/link";
import type { Category } from "@/types/product";

interface CategoryGridProps {
  categories: Category[];
}

export function CategoryGrid({ categories }: CategoryGridProps) {
  return (
    <section className="py-12 sm:py-14 bg-white" aria-label="Categorías destacadas">
      <div className="container-site">
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 sm:gap-6">
          {categories.map((category) => (
            <Link
              key={category.id}
              href={category.href}
              className="group relative aspect-square overflow-hidden bg-[#EAEAEA] block"
            >
              <Image
                src={category.image}
                alt={category.name}
                fill
                sizes="(max-width: 1024px) 50vw, 25vw"
                className="object-cover object-center transition-transform duration-700 ease-out group-hover:scale-105"
              />
              <div
                className="absolute inset-0 bg-black/15 group-hover:bg-black/25 transition-colors duration-300"
                aria-hidden="true"
              />
              <div className="absolute inset-0 flex items-center justify-center p-4">
                <span className="font-editorial text-white text-[30px] sm:text-[40px] lg:text-[44px] leading-[1.08] text-center drop-shadow-[0_1px_12px_rgba(0,0,0,0.32)]">
                  {category.displayLines.map((line, i) => (
                    <span key={line} className="block">
                      {line}
                      {i < category.displayLines.length - 1 ? "" : ""}
                    </span>
                  ))}
                </span>
              </div>
            </Link>
          ))}
        </div>
      </div>
    </section>
  );
}
