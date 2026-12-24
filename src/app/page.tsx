import { getProductRepository } from "@/lib/repositories/product.repository";
import { HeroSection } from "@/components/home/HeroSection";
import { CategoryGrid } from "@/components/home/CategoryGrid";
import { CustomDesignBanner } from "@/components/home/CustomDesignBanner";
import { CollectionBanner } from "@/components/home/CollectionBanner";
import { FeaturedProducts } from "@/components/home/FeaturedProducts";
import { TrustBadges } from "@/components/home/TrustBadges";
import { NewsletterSection } from "@/components/home/NewsletterSection";

export default async function HomePage() {
  const repo = getProductRepository();
  const [categories, featuredProducts] = await Promise.all([
    repo.findCategories(true),
    repo.findFeatured(8),
  ]);

  return (
    <>
      <HeroSection />
      <CategoryGrid categories={categories} />
      <CustomDesignBanner />
      <CollectionBanner />
      <FeaturedProducts products={featuredProducts} />
      <TrustBadges />
      <NewsletterSection />
    </>
  );
}
