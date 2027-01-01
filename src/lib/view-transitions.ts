export type ViewTransitionKind = "theme" | "filter" | "route";

export interface TransitionOrigin {
  x: number;
  y: number;
}

interface ViewTransitionLike {
  finished: Promise<void>;
  ready: Promise<void>;
  updateCallbackDone: Promise<void>;
  skipTransition: () => void;
}

type DocumentWithVT = Document & {
  startViewTransition?: (
    callback: () => void | Promise<void>
  ) => ViewTransitionLike;
};

export function prefersReducedMotion(): boolean {
  if (typeof window === "undefined") return true;
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

export function supportsViewTransitions(): boolean {
  if (typeof document === "undefined") return false;
  return typeof (document as DocumentWithVT).startViewTransition === "function";
}

export function toProductViewTransitionName(slug: string): string {
  const safe = slug.replace(/[^a-zA-Z0-9_-]/g, "-").replace(/^-+/, "");
  return `vt-prod-${safe || "item"}`;
}

/**
 * Ejecuta una actualización de DOM/estado envuelta en la View Transitions API nativa
 * cuando el navegador la soporta y el usuario no solicitó movimiento reducido.
 * Siempre hace fallback instantáneo y limpia los atributos temporales al finalizar.
 */
export function runViewTransition(
  kind: ViewTransitionKind,
  update: () => void | Promise<void>,
  options?: {
    origin?: TransitionOrigin;
    onFinished?: () => void;
  }
): void {
  if (
    typeof document === "undefined" ||
    prefersReducedMotion() ||
    !supportsViewTransitions()
  ) {
    void update();
    options?.onFinished?.();
    return;
  }

  const root = document.documentElement;
  root.dataset.vt = kind;

  if (kind === "theme") {
    const x = options?.origin?.x ?? window.innerWidth - 56;
    const y = options?.origin?.y ?? 36;
    const maxRadius = Math.hypot(
      Math.max(x, window.innerWidth - x),
      Math.max(y, window.innerHeight - y)
    );
    root.style.setProperty("--vt-x", `${Math.round(x)}px`);
    root.style.setProperty("--vt-y", `${Math.round(y)}px`);
    root.style.setProperty("--vt-r", `${Math.ceil(maxRadius)}px`);
  }

  const cleanup = () => {
    if (root.dataset.vt === kind) {
      delete root.dataset.vt;
    }
    if (kind === "theme") {
      root.style.removeProperty("--vt-x");
      root.style.removeProperty("--vt-y");
      root.style.removeProperty("--vt-r");
    }
    options?.onFinished?.();
  };

  try {
    const vt = (document as DocumentWithVT).startViewTransition!(() => update());
    vt.finished.then(cleanup, cleanup);
  } catch {
    void update();
    cleanup();
  }
}
