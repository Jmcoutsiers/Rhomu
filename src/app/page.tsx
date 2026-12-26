import { getProductRepository } from "@/lib/repositories/product.repository";
import { SEED_CATEGORIES } from "@/data/categories";
import { HeroSection } from "@/components/home/HeroSection";
import { CategoryGrid } from "@/components/home/CategoryGrid";
import { CustomDesignBanner } from "@/components/home/CustomDesignBanner";
import { CollectionBanner } from "@/components/home/CollectionBanner";
import { FeaturedProducts } from "@/components/home/FeaturedProducts";
import { TrustBadges } from "@/components/home/TrustBadges";

export const revalidate = 3600;

export default async function HomePage() {
  const repo = getProductRepository();
  const allProducts = await repo.findMany();
  const featuredProducts = allProducts.slice(0, 8);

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
