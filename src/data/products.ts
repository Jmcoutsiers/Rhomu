import type { Product } from "@/types/product";

/**
 * Catálogo local de respaldo (DATA_SOURCE=mock).
 * Respeta el mismo contrato `Product` que `DbProductRepository`, permitiendo
 * levantar la tienda sin PostgreSQL o realizar rollback inmediato si fuera necesario.
 */
export const SEED_PRODUCTS: Product[] = [
  {
    id: "prod-velador-onda",
    slug: "velador-onda",
    name: "Velador onda",
    shortDescription:
      "Lámpara de apoyo de silueta orgánica translúcida con luz cálida envolvente.",
    description:
      "Pieza escultórica fabricada mediante impresión 3D de alta precisión en bioplástico translúcido. Sus curvas continuas proyectan un resplandor cálido y difuso, ideal para mesas de luz, bibliotecas o rincones de lectura.",
    price: 38500,
    featured: true,
    active: true,
    categories: ["estrenos", "mesa-de-luz", "populares"],
    images: ["/images/products/velador-onda.jpg"],
    variants: [
      { id: "var-onda-naranja", name: "Ámbar Terracota", colorHex: "#E8651A" },
      { id: "var-onda-marfil", name: "Marfil Cálido", colorHex: "#F2EDE4" },
    ],
    specs: {
      dimensions: "22 cm alto × 19 cm diámetro",
      material: "Bioplástico PLA translúcido de origen vegetal",
      bulbSocket: "E27 (incluye lámpara LED cálida 2700K)",
      cordLength: "1,5 m con interruptor inline negro",
      leadTime: "Fabricación a demanda · 3 a 5 días hábiles",
    },
    createdAt: "2026-03-10T12:00:00Z",
    updatedAt: "2026-03-10T12:00:00Z",
  },
  {
    id: "prod-lampara-prisma",
    slug: "lampara-prisma",
    name: "Lámpara prisma",
    shortDescription:
      "Colgante geométrico plisado en tono ámbar dorado para comedores y barras.",
    description:
      "Inspirada en linternas arquitectónicas, Lámpara prisma combina aristas puras con un micro-texturado horizontal que tamiza la luz de forma pareja. Su tono ámbar aporta calidez inmediata al ambiente.",
    price: 46000,
    featured: true,
    active: true,
    categories: ["estrenos", "colgantes", "populares"],
    images: ["/images/products/lampara-prisma.jpg"],
    variants: [
      { id: "var-prisma-ambar", name: "Ámbar Dorado", colorHex: "#E69500" },
      { id: "var-prisma-crudo", name: "Crudo Natural", colorHex: "#EDE7DC" },
    ],
    specs: {
      dimensions: "30 cm alto × 32 cm diámetro",
      material: "Bioplástico PLA traslúcido alta densidad",
      bulbSocket: "E27 (apta LED hasta 15W)",
      cordLength: "1,2 m textil regulable + florón de techo",
      leadTime: "Fabricación a demanda · 3 a 5 días hábiles",
    },
    createdAt: "2026-03-08T12:00:00Z",
    updatedAt: "2026-03-08T12:00:00Z",
  },
  {
    id: "prod-lampara-espiral",
    slug: "lampara-espiral",
    name: "Lámpara espiral",
    shortDescription:
      "Colgante helicoidal blanco mate de líneas fluidas y presencia escultórica.",
    description:
      "Una superficie continua en torsión helicoidal que genera un juego sutil de luces y sombras incluso apagada. Diseñada y producida íntegramente en nuestro taller.",
    price: 48000,
    featured: true,
    active: true,
    categories: ["populares", "colgantes"],
    images: ["/images/products/lamparaSpiral/lamparaSpiral_01.webp"],
    darkImages: ["/images/products/lamparaSpiral/lamparaSpiral_01_dark.webp"],
    variants: [
      { id: "var-espiral-blanco", name: "Blanco Mate", colorHex: "#F5F4F0" },
    ],
    specs: {
      dimensions: "32 cm alto × 28 cm diámetro",
      material: "Bioplástico PLA mate difusor",
      bulbSocket: "E27 (apta LED hasta 15W)",
      cordLength: "1,2 m regulable + florón metálico",
      leadTime: "Fabricación a demanda · 3 a 5 días hábiles",
    },
    createdAt: "2026-03-05T12:00:00Z",
    updatedAt: "2026-03-05T12:00:00Z",
  },
  {
    id: "prod-lampara-cumulus-1",
    slug: "lampara-cumulus-1",
    name: "Lámpara cumulus¹",
    displayName: "Lámpara cumulus¹",
    shortDescription:
      "Primera edición de la serie orgánica cumulus con nervaduras verticales finas.",
    description:
      "Con una silueta levemente asimétrica inspirada en formaciones nubosas, cumulus¹ ofrece un volumen ligero y sereno que se adapta a espacios minimalistas y cálidos.",
    price: 50000,
    featured: true,
    active: true,
    categories: ["populares", "colgantes"],
    images: ["/images/products/lamparaCumulus1/lamparaCumulus1_01.webp"],
    darkImages: ["/images/products/lamparaCumulus1/lamparaCumulus1_01_dark.webp"],
    variants: [
      { id: "var-cumulus1-blanco", name: "Blanco Hueso", colorHex: "#F3F1EC" },
    ],
    specs: {
      dimensions: "31 cm alto × 35 cm diámetro",
      material: "Bioplástico PLA satinado",
      bulbSocket: "E27 (apta LED hasta 15W)",
      cordLength: "1,2 m regulable + florón de techo",
      leadTime: "Fabricación a demanda · 3 a 5 días hábiles",
    },
    createdAt: "2026-03-02T12:00:00Z",
    updatedAt: "2026-03-02T12:00:00Z",
  },
  {
    id: "prod-lampara-cumulus-2",
    slug: "lampara-cumulus-2",
    name: "Lámpara cumulus²",
    displayName: "Lámpara cumulus²",
    shortDescription:
      "Colgante orgánico ancho con pliegues verticales que difunden luz cálida.",
    description:
      "Segunda iteración de nuestra familia más reconocida. Su proporción horizontal amplia la vuelve ideal sobre mesas de comedor o islas de cocina, generando una luz suave sin deslumbramiento.",
    price: 50000,
    featured: true,
    active: true,
    categories: ["estrenos", "populares", "colgantes"],
    images: [
      "/images/products/lamparaCumulus2/lamparaCumulus2_01.webp",
      "/images/products/lamparaCumulus2/lamparaCumulus2_02.webp",
      "/images/products/lamparaCumulus2/lamparaCumulus2_03.webp",
    ],
    darkImages: [
      "/images/products/lamparaCumulus2/lamparaCumulus2_01_dark.webp",
      null,
      null,
    ],
    variants: [
      { id: "var-cumulus2-marfil", name: "Marfil Cálido", colorHex: "#EDE7DC" },
    ],
    specs: {
      dimensions: "28 cm alto × 38 cm diámetro",
      material: "Bioplástico PLA satinado",
      bulbSocket: "E27 (apta LED hasta 15W)",
      cordLength: "1,2 m textil regulable + florón",
      leadTime: "Fabricación a demanda · 3 a 5 días hábiles",
    },
    createdAt: "2026-02-28T12:00:00Z",
    updatedAt: "2026-02-28T12:00:00Z",
  },
  {
    id: "prod-lampara-cumulus-3",
    slug: "lampara-cumulus-3",
    name: "Lámpara cumulus³",
    displayName: "Lámpara cumulus³",
    shortDescription:
      "Volumen orgánico de mayor altura y ritmo plisado asimétrico.",
    description:
      "cumulus³ explora la asimetría escultórica en gran formato. Cada pliegue vertical captura la luz interior creando un degradado arquitectónico único desde cada ángulo.",
    price: 50000,
    featured: true,
    active: true,
    categories: ["populares", "colgantes"],
    images: ["/images/products/lamparaCumulus3/lamparaCumulus3_01.webp"],
    darkImages: ["/images/products/lamparaCumulus3/lamparaCumulus3_01_dark.webp"],
    variants: [
      { id: "var-cumulus3-blanco", name: "Blanco Nube", colorHex: "#F4F3EF" },
    ],
    specs: {
      dimensions: "36 cm alto × 36 cm diámetro",
      material: "Bioplástico PLA mate difusor",
      bulbSocket: "E27 (apta LED hasta 15W)",
      cordLength: "1,2 m regulable + florón",
      leadTime: "Fabricación a demanda · 3 a 5 días hábiles",
    },
    createdAt: "2026-02-24T12:00:00Z",
    updatedAt: "2026-02-24T12:00:00Z",
  },
  {
    id: "prod-lampara-slow",
    slug: "lampara-slow",
    name: "Lámpara slow",
    shortDescription:
      "Colgante de aletas ondulantes que genera sombras cálidas y rítmicas.",
    description:
      "Diseñada para bajar el ritmo del ambiente. Sus aletas sinuosas en color crema absorben y reflejan la luz cálida creando un efecto de profundidad orgánico.",
    price: 50000,
    featured: true,
    active: true,
    categories: ["estrenos", "colgantes"],
    images: ["/images/products/lamparaSlow/lamparaSlow_01.webp"],
    darkImages: ["/images/products/lamparaSlow/lamparaSlow_01_dark.webp"],
    variants: [
      { id: "var-slow-crema", name: "Crema Arena", colorHex: "#F2E7D3" },
    ],
    specs: {
      dimensions: "30 cm alto × 34 cm diámetro",
      material: "Bioplástico PLA cálido",
      bulbSocket: "E27 (apta LED hasta 15W)",
      cordLength: "1,2 m beige textil + florón",
      leadTime: "Fabricación a demanda · 3 a 5 días hábiles",
    },
    createdAt: "2026-02-20T12:00:00Z",
    updatedAt: "2026-02-20T12:00:00Z",
  },
  {
    id: "prod-velador-pilar",
    slug: "velador-pilar",
    name: "Velador pilar",
    shortDescription:
      "Velador compacto acanalado en naranja vibrante para mesa de luz o escritorio.",
    description:
      "Geometría arquitectónica en formato compacto. Su cuerpo acanalado de líneas verticales precisas y acabado naranja intenso convierte a Velador pilar en un acento escultórico para cualquier superficie.",
    price: 23500,
    featured: true,
    active: true,
    categories: ["mesa-de-luz", "populares", "estrenos"],
    images: [
      "/images/products/veladorPilar/veladorPilar_01.webp",
      "/images/products/veladorPilar/veladorPilar_02.webp",
      "/images/products/veladorPilar/veladorPilar_03.webp",
      "/images/products/veladorPilar/veladorPilar_04.webp",
    ],
    darkImages: [
      "/images/products/veladorPilar/veladorPilar_01_dark.webp",
      null,
      null,
      null,
    ],
    variants: [
      { id: "var-pilar-naranja", name: "Naranja Taller", colorHex: "#F05A14" },
      { id: "var-pilar-arena", name: "Arena Mate", colorHex: "#E7DFD3" },
    ],
    specs: {
      dimensions: "21 cm alto × 12 cm diámetro",
      material: "Bioplástico PLA mate acanalado",
      bulbSocket: "E27 (incluye lámpara LED G45 cálida)",
      cordLength: "1,5 m negro con interruptor",
      leadTime: "Fabricación a demanda · 3 a 5 días hábiles",
    },
    createdAt: "2026-02-15T12:00:00Z",
    updatedAt: "2026-02-15T12:00:00Z",
  },
];
