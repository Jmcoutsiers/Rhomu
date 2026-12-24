"use client";

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import type { CartItem } from "@/types/cart";
import type { Product } from "@/types/product";

interface CartContextValue {
  items: CartItem[];
  totalItems: number;
  subtotal: number;
  isOpen: boolean;
  openCart: () => void;
  closeCart: () => void;
  addItem: (product: Product, variantName?: string, quantity?: number) => void;
  removeItem: (productId: string, variantName?: string) => void;
  updateQuantity: (
    productId: string,
    quantity: number,
    variantName?: string
  ) => void;
  clearCart: () => void;
}

const STORAGE_KEY = "rhomu_cart_v1";

const CartContext = createContext<CartContextValue | null>(null);

function makeItemKey(productId: string, variantName?: string) {
  return `${productId}::${variantName ?? "default"}`;
}

export function CartProvider({ children }: { children: React.ReactNode }) {
  const [items, setItems] = useState<CartItem[]>([]);
  const [isOpen, setIsOpen] = useState(false);
  const [hydrated, setHydrated] = useState(false);

  useEffect(() => {
    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (Array.isArray(parsed)) {
          setItems(parsed);
        }
      }
    } catch {
      // Ignore corrupt storage
    } finally {
      setHydrated(true);
    }
  }, []);

  useEffect(() => {
    if (!hydrated) return;
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
    } catch {
      // Ignore storage quota errors
    }
  }, [items, hydrated]);

  const openCart = useCallback(() => setIsOpen(true), []);
  const closeCart = useCallback(() => setIsOpen(false), []);

  const addItem = useCallback(
    (product: Product, variantName?: string, quantity = 1) => {
      const resolvedVariant = variantName ?? product.variants[0]?.name;
      const targetKey = makeItemKey(product.id, resolvedVariant);

      setItems((prev) => {
        const idx = prev.findIndex(
          (i) => makeItemKey(i.productId, i.variantName) === targetKey
        );

        if (idx >= 0) {
          const updated = [...prev];
          const existing = updated[idx];
          const nextQty = Math.min(existing.quantity + quantity, product.stock);
          updated[idx] = { ...existing, quantity: Math.max(1, nextQty) };
          return updated;
        }

        return [
          ...prev,
          {
            productId: product.id,
            slug: product.slug,
            name: product.displayName ?? product.name,
            image: product.images[0],
            unitPrice: product.price,
            quantity: Math.min(quantity, Math.max(1, product.stock)),
            variantName: resolvedVariant,
            maxStock: Math.max(1, product.stock),
          },
        ];
      });

      setIsOpen(true);
    },
    []
  );

  const removeItem = useCallback((productId: string, variantName?: string) => {
    const targetKey = makeItemKey(productId, variantName);
    setItems((prev) =>
      prev.filter((i) => makeItemKey(i.productId, i.variantName) !== targetKey)
    );
  }, []);

  const updateQuantity = useCallback(
    (productId: string, quantity: number, variantName?: string) => {
      const targetKey = makeItemKey(productId, variantName);
      if (quantity <= 0) {
        setItems((prev) =>
          prev.filter(
            (i) => makeItemKey(i.productId, i.variantName) !== targetKey
          )
        );
        return;
      }

      setItems((prev) =>
        prev.map((item) =>
          makeItemKey(item.productId, item.variantName) === targetKey
            ? { ...item, quantity: Math.min(quantity, item.maxStock) }
            : item
        )
      );
    },
    []
  );

  const clearCart = useCallback(() => setItems([]), []);

  const totalItems = useMemo(
    () => items.reduce((sum, item) => sum + item.quantity, 0),
    [items]
  );

  const subtotal = useMemo(
    () => items.reduce((sum, item) => sum + item.unitPrice * item.quantity, 0),
    [items]
  );

  const value = useMemo(
    () => ({
      items,
      totalItems,
      subtotal,
      isOpen,
      openCart,
      closeCart,
      addItem,
      removeItem,
      updateQuantity,
      clearCart,
    }),
    [
      items,
      totalItems,
      subtotal,
      isOpen,
      openCart,
      closeCart,
      addItem,
      removeItem,
      updateQuantity,
      clearCart,
    ]
  );

  return <CartContext.Provider value={value}>{children}</CartContext.Provider>;
}

export function useCart() {
  const ctx = useContext(CartContext);
  if (!ctx) {
    throw new Error("useCart debe utilizarse dentro de CartProvider");
  }
  return ctx;
}
