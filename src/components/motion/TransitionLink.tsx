"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useLayoutEffect,
  useRef,
} from "react";
import type { MouseEvent, ReactNode } from "react";
import Link from "next/link";
import type { LinkProps } from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  prefersReducedMotion,
  runViewTransition,
  supportsViewTransitions,
} from "@/lib/view-transitions";

const useIsomorphicLayoutEffect =
  typeof window !== "undefined" ? useLayoutEffect : useEffect;

interface ViewTransitionContextValue {
  navigateWithTransition: (
    href: string,
    options?: { onBeforeStart?: () => void; onFinished?: () => void }
  ) => void;
  prefetchRoute: (href: string) => void;
}

const ViewTransitionContext = createContext<ViewTransitionContextValue | null>(
  null
);

/**
 * Coordina document.startViewTransition con la navegación del App Router.
 * - Prefetchea la ruta al hacer hover/focus/touch para resolver en ~20-60ms.
 * - Resuelve en useLayoutEffect al cambiar pathname para capturar el DOM nuevo
 *   exacto (incluyendo el hero del detalle para morph compartido).
 * - Incluye timeout de seguridad (1500ms) para no bloquear si la red se cuelga.
 */
export function ViewTransitionProvider({ children }: { children: ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const pendingResolveRef = useRef<(() => void) | null>(null);
  const safetyTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const prefetchedRef = useRef<Set<string>>(new Set());

  const settlePending = useCallback(() => {
    if (safetyTimerRef.current) {
      clearTimeout(safetyTimerRef.current);
      safetyTimerRef.current = null;
    }
    if (pendingResolveRef.current) {
      const resolve = pendingResolveRef.current;
      pendingResolveRef.current = null;
      resolve();
    }
  }, []);

  useIsomorphicLayoutEffect(() => {
    settlePending();
  }, [pathname, settlePending]);

  useEffect(() => settlePending, [settlePending]);

  const prefetchRoute = useCallback(
    (href: string) => {
      if (!href || href.startsWith("http") || href.startsWith("#")) return;
      if (prefetchedRef.current.has(href)) return;
      prefetchedRef.current.add(href);
      try {
        router.prefetch(href);
      } catch {
        // Ignore prefetch failures
      }
    },
    [router]
  );

  const navigateWithTransition = useCallback(
    (
      href: string,
      options?: { onBeforeStart?: () => void; onFinished?: () => void }
    ) => {
      if (prefersReducedMotion() || !supportsViewTransitions()) {
        router.push(href);
        return;
      }

      settlePending();
      options?.onBeforeStart?.();

      runViewTransition(
        "route",
        () =>
          new Promise<void>((resolve) => {
            pendingResolveRef.current = resolve;
            safetyTimerRef.current = setTimeout(settlePending, 1500);
            router.push(href);
          }),
        {
          onFinished: options?.onFinished,
        }
      );
    },
    [router, settlePending]
  );

  return (
    <ViewTransitionContext.Provider
      value={{ navigateWithTransition, prefetchRoute }}
    >
      {children}
    </ViewTransitionContext.Provider>
  );
}

interface TransitionLinkProps
  extends LinkProps,
    Omit<React.AnchorHTMLAttributes<HTMLAnchorElement>, keyof LinkProps> {
  children: ReactNode;
  ref?: React.Ref<HTMLAnchorElement>;
  onPrepareTransition?: () => (() => void) | void;
}

export function TransitionLink({
  href,
  onClick,
  onPointerEnter,
  onFocus,
  onTouchStart,
  onPrepareTransition,
  target,
  children,
  ref,
  ...rest
}: TransitionLinkProps) {
  const ctx = useContext(ViewTransitionContext);
  const pathname = usePathname();
  const hrefString = typeof href === "string" ? href : href.pathname ?? "";

  const triggerPrefetch = () => {
    if (ctx && hrefString) {
      ctx.prefetchRoute(hrefString);
    }
  };

  const handleClick = (e: MouseEvent<HTMLAnchorElement>) => {
    onClick?.(e);
    if (e.defaultPrevented) return;

    // Respetar apertura en nueva pestaña, clics secundarios y modificadores
    if (
      target === "_blank" ||
      e.button !== 0 ||
      e.metaKey ||
      e.ctrlKey ||
      e.shiftKey ||
      e.altKey
    ) {
      return;
    }

    if (!hrefString || hrefString.startsWith("http") || hrefString.startsWith("#")) {
      return;
    }

    // Evitar view transition vacía si ya estamos en el mismo pathname sin cambio de ruta
    const targetPath = hrefString.split("?")[0].split("#")[0];
    if (targetPath === pathname) {
      return;
    }

    if (!ctx || prefersReducedMotion() || !supportsViewTransitions()) {
      return;
    }

    e.preventDefault();
    let cleanup: (() => void) | void;
    ctx.navigateWithTransition(hrefString, {
      onBeforeStart: () => {
        cleanup = onPrepareTransition?.();
      },
      onFinished: () => {
        cleanup?.();
      },
    });
  };

  return (
    <Link
      ref={ref}
      href={href}
      target={target}
      onClick={handleClick}
      onPointerEnter={(e) => {
        onPointerEnter?.(e);
        triggerPrefetch();
      }}
      onFocus={(e) => {
        onFocus?.(e);
        triggerPrefetch();
      }}
      onTouchStart={(e) => {
        onTouchStart?.(e);
        triggerPrefetch();
      }}
      {...rest}
    >
      {children}
    </Link>
  );
}
