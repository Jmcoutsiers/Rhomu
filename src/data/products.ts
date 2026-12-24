import type { Product } from "@/types/product";

/**
 * Catálogo seed inicial (Fase 1).
 * Mantiene el mismo contrato de datos que la tabla `products` en database/schema.sql,
 * por lo que al migrar a PostgreSQL / Supabase los componentes de UI no requieren cambios.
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
    stock: 4,
    featured: true,
    active: true,
    categories: ["estrenos", "mesa-de-luz", "populares"],
    images: ["/images/products/velador-onda.jpg"],
    variants: [
      { id: "var-onda-naranja", name: "Ámbar Terracota", colorHex: "#E8651A", stock: 3 },
      { id: "var-onda-marfil", name: "Marfil Cálido", colorHex: "#F2EDE4", stock: 1 },
    ],
    specs: {
      dimensions: "22 cm alto × 19 cm diámetro",
      material: "Bioplástico PLA translúcido de origen vegetal",
      bulbSocket: "E27 (incluye lámpara LED cálida 2700K)",
      cordLength: "1,5 m con interruptor inline negro",
      leadTime: "Entrega inmediata · 2 a 4 días hábiles",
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
    stock: 3,
    featured: true,
    active: true,
    categories: ["estrenos", "colgantes", "populares"],
    images: ["/images/products/lampara-prisma.jpg"],
    variants: [
      { id: "var-prisma-ambar", name: "Ámbar Dorado", colorHex: "#E69500", stock: 2 },
      { id: "var-prisma-crudo", name: "Crudo Natural", colorHex: "#EDE7DC", stock: 1 },
    ],
    specs: {
      dimensions: "30 cm alto × 32 cm diámetro",
      material: "Bioplástico PLA traslúcido alta densidad",
      bulbSocket: "E27 (apta LED hasta 15W)",
      cordLength: "1,2 m textil regulable + florón de techo",
      leadTime: "Entrega inmediata · 2 a 4 días hábiles",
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
    stock: 5,
    featured: true,
    active: true,
    categories: ["populares", "colgantes"],
    images: ["/images/products/lampara-espiral.jpg"],
    variants: [
      { id: "var-espiral-blanco", name: "Blanco Mate", colorHex: "#F5F4F0", stock: 5 },
    ],
    specs: {
      dimensions: "32 cm alto × 28 cm diámetro",
      material: "Bioplástico PLA mate difusor",
      bulbSocket: "E27 (apta LED hasta 15W)",
      cordLength: "1,2 m regulable + florón metálico",
      leadTime: "2 a 5 días hábiles",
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
    stock: 2,
    featured: true,
    active: true,
    categories: ["populares", "colgantes"],
    images: ["/images/products/lampara-cumulus-1.jpg"],
    variants: [
      { id: "var-cumulus1-blanco", name: "Blanco Hueso", colorHex: "#F3F1EC", stock: 2 },
    ],
    specs: {
      dimensions: "31 cm alto × 35 cm diámetro",
      material: "Bioplástico PLA satinado",
      bulbSocket: "E27 (apta LED hasta 15W)",
      cordLength: "1,2 m regulable + florón de techo",
      leadTime: "Entrega inmediata · 2 a 4 días hábiles",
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
    stock: 1,
    featured: true,
    active: true,
    categories: ["estrenos", "populares", "colgantes"],
    images: ["/images/products/lampara-cumulus-2.jpg"],
    variants: [
      { id: "var-cumulus2-marfil", name: "Marfil Cálido", colorHex: "#EDE7DC", stock: 1 },
    ],
    specs: {
      dimensions: "28 cm alto × 38 cm diámetro",
      material: "Bioplástico PLA satinado",
      bulbSocket: "E27 (apta LED hasta 15W)",
      cordLength: "1,2 m textil regulable + florón",
      leadTime: "Última unidad en stock · envío en 24/48 hs",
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
    stock: 1,
    featured: true,
    active: true,
    categories: ["populares", "colgantes"],
    images: ["/images/products/lampara-cumulus-3.jpg"],
    variants: [
      { id: "var-cumulus3-blanco", name: "Blanco Nube", colorHex: "#F4F3EF", stock: 1 },
    ],
    specs: {
      dimensions: "36 cm alto × 36 cm diámetro",
      material: "Bioplástico PLA mate difusor",
      bulbSocket: "E27 (apta LED hasta 15W)",
      cordLength: "1,2 m regulable + florón",
      leadTime: "Última unidad en stock · envío en 24/48 hs",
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
    stock: 1,
    featured: true,
    active: true,
    categories: ["estrenos", "colgantes"],
    images: ["/images/products/lampara-slow.jpg"],
    variants: [
      { id: "var-slow-crema", name: "Crema Arena", colorHex: "#F2E7D3", stock: 1 },
    ],
    specs: {
      dimensions: "30 cm alto × 34 cm diámetro",
      material: "Bioplástico PLA cálido",
      bulbSocket: "E27 (apta LED hasta 15W)",
      cordLength: "1,2 m beige textil + florón",
      leadTime: "Última unidad en stock · envío en 24/48 hs",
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
    stock: 1,
    featured: true,
    active: true,
    categories: ["mesa-de-luz", "populares", "estrenos"],
    images: ["/images/products/velador-pilar.jpg"],
    variants: [
      { id: "var-pilar-naranja", name: "Naranja Taller", colorHex: "#F05A14", stock: 1 },
      { id: "var-pilar-arena", name: "Arena Mate", colorHex: "#E7DFD3", stock: 2 },
    ],
    specs: {
      dimensions: "21 cm alto × 12 cm diámetro",
      material: "Bioplástico PLA mate acanalado",
      bulbSocket: "E27 (incluye lámpara LED G45 cálida)",
      cordLength: "1,5 m negro con interruptor",
      leadTime: "Última unidad en naranja · envío en 24/48 hs",
    },
    createdAt: "2026-02-15T12:00:00Z",
    updatedAt: "2026-02-15T12:00:00Z",
  },
];
