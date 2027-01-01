"use client";

import { useEffect, useRef, useState } from "react";
import type { CSSProperties, ReactNode } from "react";

type RevealVariant = "up" | "fade" | "clip";
type RevealTag = "div" | "section" | "article" | "li";

interface RevealProps {
  children: ReactNode;
  className?: string;
  delay?: number;
  variant?: RevealVariant;
  as?: RevealTag;
  style?: CSSProperties;
}

/**
 * Wrapper liviano de Scroll Reveal basado en IntersectionObserver (once: true).
 * Solo anima propiedades de GPU (opacity / transform / clip-path) y respeta
 * prefers-reduced-motion desde CSS y JS.
 */
export function Reveal({
  children,
  className = "",
  delay = 0,
  variant = "up",
  as: Tag = "div",
  style,
}: RevealProps) {
  const ref = useRef<HTMLDivElement | null>(null);
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;

    if (
      typeof window === "undefined" ||
      typeof IntersectionObserver === "undefined" ||
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      setVisible(true);
      return;
    }

    // Si ya está dentro (o apenas debajo) del viewport inicial, revelar enseguida
    const rect = el.getBoundingClientRect();
    if (rect.top < window.innerHeight * 1.05 && rect.bottom > 0) {
      setVisible(true);
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            setVisible(true);
            observer.disconnect();
            break;
          }
        }
      },
      {
        threshold: 0.02,
        rootMargin: "0px 0px 80px 0px",
      }
    );

    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  const cappedDelay = Math.min(Math.max(0, delay), 180);
  const mergedStyle: CSSProperties = {
    ...style,
    ...(cappedDelay > 0
      ? ({ "--reveal-delay": `${cappedDelay}ms` } as CSSProperties)
      : {}),
  };

  return (
    <Tag
      ref={ref as React.RefObject<never>}
      data-reveal-variant={variant}
      style={mergedStyle}
      className={`reveal ${visible ? "reveal-visible" : ""} ${className}`.trim()}
    >
      {children}
    </Tag>
  );
}
