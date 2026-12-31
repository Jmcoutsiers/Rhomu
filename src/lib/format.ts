import { siteConfig } from "@/config/site";

/**
 * Formatea precios en pesos argentinos con el estilo exacto "$50.000,00"
 */
export function formatARS(amount: number): string {
  const formatted = new Intl.NumberFormat("es-AR", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(amount);

  return `$${formatted}`;
}

/**
 * Formatea montos enteros sin decimales (ej: "$100.000")
 */
export function formatARSWhole(amount: number): string {
  const formatted = new Intl.NumberFormat("es-AR", {
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(amount);

  return `$${formatted}`;
}

/**
 * Formatea precios limpios para UI: omite ",00" si el monto es entero ("$30.000")
 * y muestra decimales solo si tiene centavos reales ("$30.000,50").
 */
export function formatARSDisplay(amount: number): string {
  return Number.isInteger(amount) ? formatARSWhole(amount) : formatARS(amount);
}

export function buildWhatsAppUrl(message?: string): string {
  const text = encodeURIComponent(message ?? siteConfig.whatsapp.defaultMessage);
  return `https://wa.me/${siteConfig.whatsapp.phoneNumber}?text=${text}`;
}
