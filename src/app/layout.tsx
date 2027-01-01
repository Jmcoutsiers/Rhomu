import type { Metadata } from "next";
import { Cormorant_Garamond, Inter, Space_Mono } from "next/font/google";
import "./globals.css";
import { siteConfig } from "@/config/site";
import { getProductRepository } from "@/lib/repositories/product.repository";
import { CartProvider } from "@/context/cart-context";
import { ThemeProvider } from "@/context/theme-context";
import { ViewTransitionProvider } from "@/components/motion/TransitionLink";
import { THEME_STORAGE_KEY } from "@/lib/theme";
import { Header } from "@/components/layout/Header";
import { Footer } from "@/components/layout/Footer";
import { CartDrawer } from "@/components/layout/CartDrawer";
import { WhatsAppButton } from "@/components/layout/WhatsAppButton";

const inter = Inter({
  subsets: ["latin"],
  weight: ["300", "400", "500", "600", "700"],
  variable: "--font-inter",
  display: "swap",
});

const cormorant = Cormorant_Garamond({
  subsets: ["latin"],
  weight: ["300", "400", "500", "600"],
  variable: "--font-cormorant",
  display: "swap",
});

const spaceMono = Space_Mono({
  subsets: ["latin"],
  weight: ["400", "700"],
  variable: "--font-space-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: {
    default: `${siteConfig.brand.name} — ${siteConfig.brand.tagline}`,
    template: `%s | ${siteConfig.brand.name}`,
  },
  description: siteConfig.brand.description,
};

export default async function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  let navCategories: { label: string; href: string }[] = [];
  try {
    const repo = getProductRepository();
    const [cats, prods] = await Promise.all([
      repo.findCategories(),
      repo.findMany(),
    ]);
    const usedSlugs = new Set<string>();
    for (const p of prods) {
      if (p.categorySlug) usedSlugs.add(p.categorySlug);
      for (const slug of p.categories) usedSlugs.add(slug);
    }
    const activeCats =
      usedSlugs.size > 0 ? cats.filter((c) => usedSlugs.has(c.slug)) : cats;
    navCategories = activeCats.map((c) => ({
      label: c.name,
      href: c.href,
    }));
  } catch {
    navCategories = [];
  }

  const themeInitScript = `(function(){try{if(localStorage.getItem('${THEME_STORAGE_KEY}')==='dark'){document.documentElement.classList.add('dark');}}catch(e){}})();`;

  return (
    <html
      lang="es"
      suppressHydrationWarning
      className={`${inter.variable} ${cormorant.variable} ${spaceMono.variable}`}
    >
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeInitScript }} />
      </head>
      <body className="min-h-screen flex flex-col bg-white text-[#1c1c1c] dark:bg-[#111111] dark:text-[#F2EFE9] transition-colors duration-300">
        <ThemeProvider>
          <ViewTransitionProvider>
            <CartProvider>
              <Header categories={navCategories} />
              <main className="flex-1">{children}</main>
              <Footer categories={navCategories} />
              <CartDrawer />
              <WhatsAppButton />
            </CartProvider>
          </ViewTransitionProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
