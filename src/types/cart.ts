export interface CartItem {
  productId: string;
  slug: string;
  name: string;
  image: string;
  darkImage?: string | null;
  unitPrice: number;
  quantity: number;
  variantName?: string;
}
