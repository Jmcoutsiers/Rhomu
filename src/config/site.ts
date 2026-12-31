export const siteConfig = {
  brand: {
    name: "rhomu",
    tagline: "Luz escultórica",
    description:
      "Piezas de iluminación diseñadas y fabricadas en nuestro taller mediante impresión 3D arquitectónica.",
    collectionLabel: "COLECCIÓN 2026",
    city: "Córdoba",
    email: "rhomu02@gmail.com",
  },
  commerce: {
    currency: "ARS",
    locale: "es-AR",
  },
  whatsapp: {
    // Formato internacional sin "+" ni espacios, ej: 5491112345678
    phoneNumber: process.env.NEXT_PUBLIC_WHATSAPP_NUMBER ?? "5491100000000",
    defaultMessage:
      "Hola! Quisiera hacer una consulta sobre las piezas de iluminación.",
  },
  social: {
    instagram: "https://www.instagram.com/rhomudesing?lqvp=dzF1MnQ4ZXpwM3Zj",
    instagramHandle: "@rhomudesing",
    tiktok: "https://www.tiktok.com/@rhomu.arg",
    tiktokHandle: "@rhomu.arg",
    pinterest: "https://ar.pinterest.com/rhomudesigns/",
    pinterestHandle: "@rhomudesigns",
  },
  navigation: {
    categories: [
      { label: "Iluminación", href: "/productos?categoria=iluminacion" },
      { label: "Decoración", href: "/productos?categoria=decoracion" },
      { label: "Mesa de luz", href: "/productos?categoria=iluminacion&subcategoria=Veladores" },
    ],
  },
} as const;
