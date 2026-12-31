import { getProductRepository } from "@/lib/repositories/product.repository";
import { SEED_CATEGORIES } from "@/data/categories";
import { HeroSection } from "@/components/home/HeroSection";
import { CategoryGrid } from "@/components/home/CategoryGrid";
import { CustomDesignBanner } from "@/components/home/CustomDesignBanner";
import { CollectionBanner } from "@/components/home/CollectionBanner";
import { FeaturedProducts } from "@/components/home/FeaturedProducts";
import { TrustBadges } from "@/components/home/TrustBadges";
import type { Product } from "@/types/product";

export const revalidate = 3600;

/**
 * Curaduría dinámica de las 8 piezas destacadas en la Home:
 * 1) Prioriza piezas marcadas como Populares o Estrenos.
 * 2) Luego prioriza Iluminación intercalando Veladores, Colgantes y Familias
 *    para mostrar variedad escultórica real bajo "Luz escultórica".
 * 3) Completa con el resto del catálogo solo si hiciera falta.
 */
function selectHomeFeaturedProducts(products: Product[], limit = 8): Product[] {
  const picked: Product[] = [];
  const seen = new Set<string>();

  const pushUnique = (item: Product) => {
    if (picked.length >= limit || seen.has(item.id)) return;
    seen.add(item.id);
    picked.push(item);
  };

  for (const p of products) {
    if (p.isPopular || p.isNew) pushUnique(p);
  }

  const lighting = products.filter(
    (p) =>
      !seen.has(p.id) &&
      (p.categorySlug === "iluminacion" || p.categories.includes("iluminacion"))
  );

  const veladores = lighting.filter(
    (p) => p.subcategoryName?.toLowerCase() === "veladores"
  );
  const colgantes = lighting.filter(
    (p) => p.subcategoryName?.toLowerCase() === "colgantes"
  );
  const otherLighting = lighting.filter(
    (p) =>
      p.subcategoryName?.toLowerCase() !== "veladores" &&
      p.subcategoryName?.toLowerCase() !== "colgantes"
  );

  const buckets = [veladores, colgantes, otherLighting];
  let round = 0;
  while (picked.length < limit) {
    let addedInRound = false;
    for (const bucket of buckets) {
      if (round < bucket.length) {
        pushUnique(bucket[round]);
        addedInRound = true;
      }
    }
    if (!addedInRound) break;
    round++;
  }

  for (const p of products) {
    pushUnique(p);
  }

  return picked;
}

export default async function HomePage() {
  const repo = getProductRepository();
  const allProducts = await repo.findMany();
  const featuredProducts = selectHomeFeaturedProducts(allProducts, 8);

  return (
    <>
      <HeroSection />
      <CategoryGrid categories={SEED_CATEGORIES} />
      <CustomDesignBanner />
      <CollectionBanner />
      <FeaturedProducts
        products={featuredProducts}
        totalProductsCount={allProducts.length}
      />
      <TrustBadges />
    </>
  );
}
