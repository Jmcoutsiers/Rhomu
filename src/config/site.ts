export const siteConfig = {
  brand: {
    name: "rhomu",
    tagline: "Luz escultórica",
    description:
      "Piezas de iluminación diseñadas y fabricadas en nuestro taller mediante impresión 3D arquitectónica. Envíos a todo el país.",
    collectionLabel: "COLECCIÓN 2026",
    city: "Buenos Aires, Argentina",
    email: "hola@rhomu.com.ar",
  },
  announcement: {
    messages: ["Envíos a todo el país", "Hasta 12 cuotas"],
  },
  commerce: {
    currency: "ARS",
    locale: "es-AR",
    freeShippingThreshold: Number(
      process.env.NEXT_PUBLIC_FREE_SHIPPING_THRESHOLD ?? 100000
    ),
    installmentsText: "Hasta 12 cuotas",
  },
  whatsapp: {
    // Formato internacional sin "+" ni espacios, ej: 5491112345678
    phoneNumber: process.env.NEXT_PUBLIC_WHATSAPP_NUMBER ?? "5491100000000",
    defaultMessage:
      "Hola! Quisiera hacer una consulta sobre las piezas de iluminación.",
  },
  social: {
    instagram: "https://instagram.com",
    facebook: "https://facebook.com",
    tiktok: "https://tiktok.com",
    pinterest: "https://pinterest.com",
  },
  navigation: {
    categories: [
      { label: "Estrenos", href: "/productos?categoria=estrenos" },
      { label: "Populares", href: "/productos?categoria=populares" },
      { label: "Mesa de luz", href: "/productos?categoria=mesa-de-luz" },
      { label: "Colgantes", href: "/productos?categoria=colgantes" },
    ],
    productsMenu: [
      { label: "Ver toda la colección", href: "/productos" },
      { label: "Lámparas colgantes", href: "/productos?categoria=colgantes" },
      { label: "Veladores y mesa de luz", href: "/productos?categoria=mesa-de-luz" },
      { label: "Diseño personalizado", href: "/contacto#personalizado" },
    ],
  },
} as const;
