"use client";

import { useEffect, useRef, useState } from "react";
import type { CSSProperties } from "react";
import Image from "next/image";
import { TransitionLink } from "@/components/motion/TransitionLink";
import { toProductViewTransitionName } from "@/lib/view-transitions";
import {
  Check,
  ChevronLeft,
  ChevronRight,
  Moon,
  ShieldCheck,
  ShoppingCart,
  Sun,
  ZoomIn,
} from "lucide-react";
import Lightbox from "yet-another-react-lightbox";
import Zoom from "yet-another-react-lightbox/plugins/zoom";
import Thumbnails from "yet-another-react-lightbox/plugins/thumbnails";
import "yet-another-react-lightbox/styles.css";
import "yet-another-react-lightbox/plugins/thumbnails.css";
import type { Product } from "@/types/product";
import { MAX_CART_ITEM_QUANTITY, useCart } from "@/context/cart-context";
import { useTheme } from "@/context/theme-context";
import {
  buildWhatsAppUrl,
  formatARSDisplay,
  formatARSWhole,
} from "@/lib/format";
import { siteConfig } from "@/config/site";
import { WhatsAppIcon } from "@/components/layout/SocialIcons";

interface ProductDetailClientProps {
  product: Product;
}

const SECTION_HEADINGS = new Set([
  "diseño y fabricación",
  "detalles técnicos",
  "detalles técnicos:",
]);

function renderFormattedDescription(description: string) {
  const lines = description
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean);

  if (lines.length === 0) return null;

  return (
    <div className="space-y-2.5 text-[14.5px] leading-relaxed text-[#444444] dark:text-[#C5C0B7]">
      {lines.map((line, idx) => {
        const normalized = line.toLowerCase();
        if (SECTION_HEADINGS.has(normalized)) {
          return (
            <h2
              key={idx}
              className="pt-3 text-[12px] uppercase tracking-[0.12em] text-[#141414] dark:text-[#F2EFE9] font-semibold"
            >
              {line.replace(/:$/, "")}
            </h2>
          );
        }

        if (line.startsWith("-") || line.startsWith("•")) {
          const clean = line.replace(/^[-•]\s*/, "");
          const colonIdx = clean.indexOf(":");
          if (colonIdx > 0 && colonIdx < 36) {
            const label = clean.slice(0, colonIdx).trim();
            const value = clean.slice(colonIdx + 1).trim();
            if (value) {
              return (
                <p
                  key={idx}
                  className="text-[13.5px] text-[#444444] dark:text-[#C5C0B7] pl-3 border-l border-[#E5E5E5] dark:border-[#32302D]"
                >
                  <span className="font-medium text-[#1c1c1c] dark:text-[#F2EFE9]">
                    {label}:
                  </span>{" "}
                  {value}
                </p>
              );
            }
            return null;
          }
          return (
            <p
              key={idx}
              className="text-[13.5px] text-[#444444] dark:text-[#C5C0B7] pl-3 border-l border-[#E5E5E5] dark:border-[#32302D]"
            >
              {clean}
            </p>
          );
        }

        return <p key={idx}>{line}</p>;
      })}
    </div>
  );
}

export function ProductDetailClient({ product }: ProductDetailClientProps) {
  const { addItem } = useCart();
  const { isDark } = useTheme();
  const [selectedVariantId, setSelectedVariantId] = useState(
    product.variants[0]?.id ?? ""
  );
  const [selectedImageIdx, setSelectedImageIdx] = useState(0);
  const [quantity, setQuantity] = useState(1);
  const [lightboxOpen, setLightboxOpen] = useState(false);
  const [previewOpposite, setPreviewOpposite] = useState(false);
  const [isImageHovered, setIsImageHovered] = useState(false);
  const [lightboxForceOpposite, setLightboxForceOpposite] = useState(false);
  const [hasSwitchedImage, setHasSwitchedImage] = useState(false);
  const [justAdded, setJustAdded] = useState(false);
  const addedTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    return () => {
      if (addedTimerRef.current) clearTimeout(addedTimerRef.current);
    };
  }, []);

  const vtHeroName = toProductViewTransitionName(product.slug);

  // Al cambiar el tema global, reseteamos la vista manual para acompañar el tema elegido
  useEffect(() => {
    setPreviewOpposite(false);
  }, [isDark]);

  const selectedVariant =
    product.variants.find((v) => v.id === selectedVariantId) ??
    product.variants[0];

  const effectivePrice = product.price + (selectedVariant?.priceDelta ?? 0);
  const maxQty = MAX_CART_ITEM_QUANTITY;

  const activeImage = product.images[selectedImageIdx] ?? product.images[0];
  const activeDarkImage = product.darkImages?.[selectedImageIdx] ?? null;
  const hasMultipleImages = product.images.length > 1;
  const hasMultipleVariants = product.variants.length > 1;

  // Vista que se muestra en el Lightbox: respeta tanto el toggle manual como el hover activo al hacer clic en la foto
  const lightboxUsesDark = isDark !== lightboxForceOpposite;
  const slides = product.images.map((src, idx) => ({
    src: lightboxUsesDark ? (product.darkImages?.[idx] ?? src) : src,
    alt: `${product.displayName ?? product.name} — imagen ${idx + 1}`,
  }));

  const specRows = [
    { label: "Dimensiones", value: product.specs?.dimensions },
    { label: "Material", value: product.specs?.material },
    { label: "Portalámpara", value: product.specs?.bulbSocket },
    { label: "Cable", value: product.specs?.cordLength },
    { label: "Plazo", value: product.specs?.leadTime },
  ].filter((row): row is { label: string; value: string } => Boolean(row.value));

  const consultMessage = [
    `Hola ${siteConfig.brand.name}! Quiero consultar por "${product.displayName ?? product.name}"`,
    selectedVariant ? `Color: ${selectedVariant.name}` : null,
    `Precio publicado: ${formatARSDisplay(effectivePrice)}`,
  ]
    .filter(Boolean)
    .join(" · ");

  function selectImageAndSyncVariant(nextIdx: number) {
    if (nextIdx !== selectedImageIdx) {
      setHasSwitchedImage(true);
    }
    setSelectedImageIdx(nextIdx);
    if (hasMultipleVariants && nextIdx < product.variants.length) {
      setSelectedVariantId(product.variants[nextIdx].id);
    }
  }

  function handlePrevImage() {
    if (!hasMultipleImages) return;
    const nextIdx =
      selectedImageIdx === 0 ? product.images.length - 1 : selectedImageIdx - 1;
    selectImageAndSyncVariant(nextIdx);
  }

  function handleNextImage() {
    if (!hasMultipleImages) return;
    const nextIdx =
      selectedImageIdx === product.images.length - 1 ? 0 : selectedImageIdx + 1;
    selectImageAndSyncVariant(nextIdx);
  }

  function openLightbox(fromImageClick: boolean) {
    const showingOpposite =
      Boolean(activeDarkImage) &&
      (previewOpposite !== (fromImageClick && isImageHovered));
    setLightboxForceOpposite(showingOpposite);
    setLightboxOpen(true);
  }

  const currentlyShowingDarkWithoutHover = isDark !== previewOpposite;

  return (
    <>
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-14 items-start">
        {/* Galería interactiva con zoom (yet-another-react-lightbox) */}
        <div className="lg:col-span-7 space-y-3">
          <div
            style={{ "--vt-hero-name": vtHeroName } as CSSProperties}
            className="vt-detail-hero relative aspect-square w-full bg-[#EFEFEF] dark:bg-[#1A1A1A] ring-1 ring-inset ring-black/[0.06] dark:ring-white/[0.08] overflow-hidden transition-colors duration-300"
          >
            {activeImage ? (
              <>
                <button
                  key={`${selectedImageIdx}-${activeImage}`}
                  type="button"
                  onClick={() => openLightbox(true)}
                  onPointerEnter={(e) => {
                    if (e.pointerType === "mouse") setIsImageHovered(true);
                  }}
                  onPointerLeave={() => setIsImageHovered(false)}
                  className={`${hasSwitchedImage ? "animate-gallery-fade " : ""}swap-trigger group/media relative block w-full h-full cursor-zoom-in focus:outline-none ${
                    previewOpposite ? "swap-forced" : ""
                  }`}
                  aria-label="Ampliar foto con zoom"
                >
                  {activeDarkImage ? (
                    <>
                      <Image
                        src={activeImage}
                        alt={product.name}
                        fill
                        priority
                        sizes="(max-width: 1024px) 100vw, 58vw"
                        className="object-cover object-center transition-transform duration-500 ease-out theme-swap-base group-hover/media:scale-[1.03]"
                      />
                      <Image
                        src={activeDarkImage}
                        alt={`${product.name} — vista oscura`}
                        fill
                        priority
                        sizes="(max-width: 1024px) 100vw, 58vw"
                        className="object-cover object-center transition-[opacity,transform] duration-500 ease-out theme-swap-overlay group-hover/media:scale-[1.03]"
                      />
                    </>
                  ) : (
                    <Image
                      src={activeImage}
                      alt={product.name}
                      fill
                      priority
                      sizes="(max-width: 1024px) 100vw, 58vw"
                      className="object-cover object-center transition-transform duration-500 ease-out group-hover/media:scale-[1.03]"
                    />
                  )}
                </button>

                {/* Botón discreto para alternar vista clara/oscura (clave en mobile/touch y útil en desktop) */}
                {activeDarkImage && (
                  <button
                    type="button"
                    onClick={() => setPreviewOpposite((prev) => !prev)}
                    className="btn-press absolute bottom-3.5 left-3.5 z-10 inline-flex items-center gap-1.5 bg-white/90 hover:bg-white dark:bg-[#181817]/90 dark:hover:bg-[#181817] backdrop-blur-xs text-[#141414] dark:text-[#F2EFE9] text-[12px] font-medium px-3 py-1.5 shadow-sm border border-black/10 dark:border-white/15 cursor-pointer"
                    aria-pressed={previewOpposite}
                  >
                    {currentlyShowingDarkWithoutHover ? (
                      <>
                        <Sun className="w-3.5 h-3.5" strokeWidth={1.7} />
                        <span>Vista clara</span>
                      </>
                    ) : (
                      <>
                        <Moon className="w-3.5 h-3.5" strokeWidth={1.7} />
                        <span>Vista oscura</span>
                      </>
                    )}
                  </button>
                )}

                {/* Botón Ampliar aislado del hover de la foto */}
                <button
                  type="button"
                  onClick={() => openLightbox(false)}
                  className="btn-press absolute bottom-3.5 right-3.5 z-10 inline-flex items-center gap-1.5 bg-white/90 hover:bg-white dark:bg-[#181817]/90 dark:hover:bg-[#181817] backdrop-blur-xs text-[#141414] dark:text-[#F2EFE9] text-[12px] font-medium px-3 py-1.5 shadow-sm border border-black/10 dark:border-white/15 cursor-pointer"
                  aria-label="Ampliar foto con zoom"
                >
                  <ZoomIn className="w-3.5 h-3.5" strokeWidth={1.7} />
                  <span>Ampliar</span>
                </button>

                {hasMultipleImages && (
                  <>
                    <button
                      type="button"
                      onClick={handlePrevImage}
                      aria-label="Foto anterior"
                      className="btn-press absolute left-3 top-1/2 -translate-y-1/2 z-10 w-9 h-9 bg-white/85 hover:bg-white dark:bg-[#181817]/85 dark:hover:bg-[#181817] text-[#141414] dark:text-[#F2EFE9] flex items-center justify-center shadow-sm border border-black/10 dark:border-white/15 cursor-pointer"
                    >
                      <ChevronLeft className="w-4 h-4" strokeWidth={1.7} />
                    </button>
                    <button
                      type="button"
                      onClick={handleNextImage}
                      aria-label="Foto siguiente"
                      className="btn-press absolute right-3 top-1/2 -translate-y-1/2 z-10 w-9 h-9 bg-white/85 hover:bg-white dark:bg-[#181817]/85 dark:hover:bg-[#181817] text-[#141414] dark:text-[#F2EFE9] flex items-center justify-center shadow-sm border border-black/10 dark:border-white/15 cursor-pointer"
                    >
                      <ChevronRight className="w-4 h-4" strokeWidth={1.7} />
                    </button>
                  </>
                )}
              </>
            ) : (
              <div className="w-full h-full flex flex-col items-center justify-center p-10 text-center bg-[#F4F2EE] dark:bg-[#1C1B19]">
                <span className="font-editorial text-[42px] text-[#7A756C] dark:text-[#9E9990]">
                  rhomu
                </span>
                <span className="text-[12px] uppercase tracking-[0.16em] text-[#9A948A] dark:text-[#78736B] mt-2">
                  Foto próximamente
                </span>
              </div>
            )}
          </div>

          {hasMultipleImages && (
            <div className="grid grid-cols-4 sm:grid-cols-5 gap-2.5">
              {product.images.map((url, idx) => {
                const darkThumb = product.darkImages?.[idx] ?? null;
                return (
                  <button
                    key={`${url}-${idx}`}
                    type="button"
                    onClick={() => selectImageAndSyncVariant(idx)}
                    className={`btn-press relative aspect-square overflow-hidden border cursor-pointer ${
                      idx === selectedImageIdx
                        ? "border-[#141414] ring-1 ring-[#141414] dark:border-[#F2EFE9] dark:ring-[#F2EFE9] opacity-100"
                        : "border-[#E5E5E5] hover:border-[#999999] dark:border-[#2E2D2A] dark:hover:border-[#7A756C] opacity-80 hover:opacity-100"
                    }`}
                    aria-label={`Ver imagen ${idx + 1}`}
                  >
                    {darkThumb ? (
                      <>
                        <Image
                          src={url}
                          alt={`${product.name} vista ${idx + 1}`}
                          fill
                          sizes="120px"
                          className="object-cover theme-only-light"
                        />
                        <Image
                          src={darkThumb}
                          alt={`${product.name} vista oscura ${idx + 1}`}
                          fill
                          sizes="120px"
                          className="object-cover transition-opacity duration-300 theme-only-dark"
                        />
                      </>
                    ) : (
                      <Image
                        src={url}
                        alt={`${product.name} vista ${idx + 1}`}
                        fill
                        sizes="120px"
                        className="object-cover"
                      />
                    )}
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {/* Información y compra */}
        <div className="detail-info-enter lg:col-span-5 space-y-6">
          <div className="space-y-2 border-b border-[#EAEAEA] dark:border-[#262523] pb-6">
            <nav className="text-[12.5px] text-[#777777] dark:text-[#9E9990] flex items-center gap-2 flex-wrap">
              <TransitionLink href="/" className="hover:text-black dark:hover:text-white transition-colors">
                Inicio
              </TransitionLink>
              <span>/</span>
              <TransitionLink
                href="/productos"
                className="hover:text-black dark:hover:text-white transition-colors"
              >
                Productos
              </TransitionLink>
              {product.categorySlug && product.categoryName && (
                <>
                  <span>/</span>
                  <TransitionLink
                    href={`/productos?categoria=${encodeURIComponent(product.categorySlug)}`}
                    className="hover:text-black dark:hover:text-white transition-colors"
                  >
                    {product.categoryName}
                  </TransitionLink>
                </>
              )}
              {product.subcategoryName && product.categorySlug && (
                <>
                  <span>/</span>
                  <TransitionLink
                    href={`/productos?categoria=${encodeURIComponent(product.categorySlug)}&subcategoria=${encodeURIComponent(product.subcategoryName)}`}
                    className="hover:text-black dark:hover:text-white transition-colors"
                  >
                    {product.subcategoryName}
                  </TransitionLink>
                </>
              )}
            </nav>

            <h1 className="font-editorial text-[40px] sm:text-[48px] text-[#141414] dark:text-[#F5F2EC] leading-[1.08]">
              {product.displayName ?? product.name}
            </h1>

            <p className="text-[28px] font-bold text-[#141414] dark:text-[#F5F2EC] pt-1 tabular-nums">
              {formatARSDisplay(effectivePrice)}
            </p>
          </div>

          {/* Selector de color / variante */}
          {product.variants.length > 0 && (
            <div className="space-y-2.5">
              <p className="text-[13px] text-[#333333] dark:text-[#A6A199]">
                Color:{" "}
                <span className="font-medium text-[#141414] dark:text-[#F2EFE9]">
                  {selectedVariant?.name}
                </span>
              </p>

              {hasMultipleVariants ? (
                <div className="flex flex-wrap items-center gap-2.5">
                  {product.variants.map((variant, variantIdx) => {
                    const active = variant.id === selectedVariant?.id;
                    return (
                      <button
                        key={variant.id}
                        type="button"
                        onClick={() => {
                          setSelectedVariantId(variant.id);
                          setQuantity(1);
                          if (
                            variantIdx < product.images.length &&
                            variantIdx !== selectedImageIdx
                          ) {
                            setHasSwitchedImage(true);
                            setSelectedImageIdx(variantIdx);
                          }
                        }}
                        className={`btn-press inline-flex items-center gap-2 px-3 py-1.5 border text-[13px] cursor-pointer ${
                          active
                            ? "border-[#141414] bg-[#FAFAFA] text-[#141414] ring-1 ring-[#141414]/15 dark:border-[#F2EFE9] dark:bg-[#22211E] dark:text-[#F2EFE9] dark:ring-[#F2EFE9]/20"
                            : "border-[#DEDEDE] text-[#555555] hover:border-[#999999] dark:border-[#34322F] dark:text-[#A6A199] dark:hover:border-[#7A756C]"
                        }`}
                      >
                        <span
                          className={`w-4 h-4 rounded-full border border-black/15 dark:border-white/25 shrink-0 transition-transform duration-150 ${
                            active ? "scale-110" : ""
                          }`}
                          style={{ backgroundColor: variant.colorHex }}
                        />
                        <span>{variant.name}</span>
                        {variant.priceDelta != null &&
                          variant.priceDelta !== 0 && (
                            <span className="text-[11.5px] text-[#666666] dark:text-[#9E9990]">
                              ({variant.priceDelta > 0 ? "+" : ""}
                              {formatARSWhole(variant.priceDelta)})
                            </span>
                          )}
                      </button>
                    );
                  })}
                </div>
              ) : (
                selectedVariant && (
                  <div className="inline-flex items-center gap-2 px-3 py-1.5 border border-[#EAEAEA] dark:border-[#2C2A27] bg-[#FAFAFA] dark:bg-[#191817] text-[13px] text-[#333333] dark:text-[#D4D0C8]">
                    <span
                      className="w-4 h-4 rounded-full border border-black/15 dark:border-white/25 shrink-0"
                      style={{ backgroundColor: selectedVariant.colorHex }}
                    />
                    <span>{selectedVariant.name}</span>
                  </div>
                )
              )}
            </div>
          )}

          {/* Botones Carrito y WhatsApp */}
          <div className="space-y-3 pt-1">
            <div className="flex items-stretch gap-3">
              <div className="inline-flex items-center border border-[#D4D4D4] dark:border-[#34322F]">
                <button
                  type="button"
                  onClick={() => setQuantity((q) => Math.max(1, q - 1))}
                  disabled={quantity <= 1}
                  className="btn-press w-10 h-11 text-[16px] text-[#1c1c1c] dark:text-[#F2EFE9] hover:bg-[#F5F5F5] dark:hover:bg-[#22211F] disabled:opacity-35 cursor-pointer"
                  aria-label="Restar cantidad"
                >
                  −
                </button>
                <span className="w-10 text-center text-[14px] text-[#1c1c1c] dark:text-[#F2EFE9] tabular-nums">
                  {quantity}
                </span>
                <button
                  type="button"
                  onClick={() => setQuantity((q) => Math.min(maxQty, q + 1))}
                  disabled={quantity >= maxQty}
                  className="btn-press w-10 h-11 text-[16px] text-[#1c1c1c] dark:text-[#F2EFE9] hover:bg-[#F5F5F5] dark:hover:bg-[#22211F] disabled:opacity-35 cursor-pointer"
                  aria-label="Sumar cantidad"
                >
                  +
                </button>
              </div>

              <button
                type="button"
                onClick={() => {
                  addItem(product, selectedVariant?.name, quantity);
                  setJustAdded(true);
                  if (addedTimerRef.current) clearTimeout(addedTimerRef.current);
                  addedTimerRef.current = setTimeout(
                    () => setJustAdded(false),
                    950
                  );
                }}
                className="btn-press flex-1 inline-flex items-center justify-center gap-2 bg-[#141414] hover:bg-[#333333] dark:bg-[#F2EFE9] dark:hover:bg-white text-white dark:text-[#141414] text-[14.5px] font-medium px-6 py-3 cursor-pointer"
              >
                {justAdded ? (
                  <>
                    <Check className="w-4 h-4" strokeWidth={2} />
                    <span>Agregado al carrito</span>
                  </>
                ) : (
                  <>
                    <ShoppingCart className="w-4 h-4" strokeWidth={1.7} />
                    <span>Agregar al carrito</span>
                  </>
                )}
              </button>
            </div>

            <a
              href={buildWhatsAppUrl(consultMessage)}
              target="_blank"
              rel="noopener noreferrer"
              className="btn-press flex items-center justify-center gap-2 w-full text-center border border-[#DCDCDC] hover:border-[#141414] dark:border-[#34322F] dark:hover:border-[#E8E4DC] bg-white hover:bg-[#FAF8F4] dark:bg-[#171615] dark:hover:bg-[#1F1D1A] text-[#141414] dark:text-[#F2EFE9] font-medium text-[14px] py-2.5 px-4"
            >
              <WhatsAppIcon className="w-[18px] h-[18px] text-[#1B8A45] dark:text-[#5BE68C] shrink-0" />
              <span>Consultar por WhatsApp</span>
            </a>
          </div>

          {/* Descripción formateada desde la BD */}
          {product.description && (
            <div className="border-t border-[#EAEAEA] dark:border-[#262523] pt-6">
              {renderFormattedDescription(product.description)}
            </div>
          )}

          {/* Ficha técnica (solo si hay datos cargados) */}
          {specRows.length > 0 && (
            <div className="border-t border-[#EAEAEA] dark:border-[#262523] pt-6 space-y-3">
              <h2 className="text-[12px] uppercase tracking-[0.12em] text-[#141414] dark:text-[#F2EFE9] font-medium">
                Especificaciones
              </h2>
              <dl className="divide-y divide-[#F0F0F0] dark:divide-[#242321] text-[13.5px]">
                {specRows.map((row) => (
                  <div
                    key={row.label}
                    className="py-2.5 flex justify-between gap-4"
                  >
                    <dt className="text-[#666666] dark:text-[#9E9990]">
                      {row.label}
                    </dt>
                    <dd className="text-[#1c1c1c] dark:text-[#F2EFE9] text-right">
                      {row.value}
                    </dd>
                  </div>
                ))}
              </dl>
            </div>
          )}

          <div className="bg-[#F6F6F6] dark:bg-[#191817] dark:border dark:border-[#262523] p-4 space-y-2 text-[12.5px] text-[#444444] dark:text-[#B5B0A8]">
            <p className="flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 shrink-0" strokeWidth={1.5} />
              Fabricación propia en nuestro taller · garantía directa.
            </p>
            <p className="flex items-center gap-2">
              <Check className="w-4 h-4 shrink-0" strokeWidth={1.5} />
              Adaptamos medidas y colores bajo pedido.
            </p>
          </div>
        </div>
      </div>

      {/* Lightbox con Zoom y Thumbnails */}
      {slides.length > 0 && (
        <Lightbox
          open={lightboxOpen}
          close={() => setLightboxOpen(false)}
          index={selectedImageIdx}
          slides={slides}
          plugins={hasMultipleImages ? [Zoom, Thumbnails] : [Zoom]}
          labels={{
            Close: "Cerrar",
            Previous: "Anterior",
            Next: "Siguiente",
            "Zoom in": "Acercar",
            "Zoom out": "Alejar",
          }}
          zoom={{
            maxZoomPixelRatio: 3,
            zoomInMultiplier: 2,
            doubleTapDelay: 300,
            doubleClickDelay: 300,
            doubleClickMaxStops: 2,
            keyboardMoveDistance: 50,
            wheelZoomDistanceFactor: 100,
            pinchZoomDistanceFactor: 100,
            scrollToZoom: true,
          }}
          thumbnails={
            hasMultipleImages
              ? {
                  position: "bottom",
                  width: 84,
                  height: 84,
                  border: 1,
                  borderRadius: 2,
                  padding: 2,
                  gap: 10,
                }
              : undefined
          }
          on={{
            view: ({ index }) => selectImageAndSyncVariant(index),
          }}
        />
      )}
    </>
  );
}
