import { revalidatePath, revalidateTag } from "next/cache";
import { NextRequest, NextResponse } from "next/server";
import { CATALOG_CACHE_TAG } from "@/lib/repositories/db-product.repository";

/**
 * Endpoint on-demand invocado por la app de escritorio ("Publicar cambios en la web")
 * para invalidar inmediatamente el caché del catálogo sin redesplegar.
 */
export async function POST(request: NextRequest) {
  const expectedSecret = process.env.REVALIDATE_SECRET;
  if (!expectedSecret) {
    return NextResponse.json(
      { error: "REVALIDATE_SECRET no configurado en el servidor." },
      { status: 503 }
    );
  }

  const authHeader = request.headers.get("authorization");
  const bearerToken = authHeader?.startsWith("Bearer ")
    ? authHeader.slice(7).trim()
    : null;
  const headerToken = request.headers.get("x-revalidate-secret")?.trim() ?? null;
  const provided = bearerToken ?? headerToken;

  if (!provided || provided !== expectedSecret) {
    return NextResponse.json({ error: "No autorizado." }, { status: 401 });
  }

  revalidateTag(CATALOG_CACHE_TAG);
  revalidatePath("/", "layout");
  revalidatePath("/productos");
  revalidatePath("/productos/[slug]", "page");

  return NextResponse.json({
    revalidated: true,
    tag: CATALOG_CACHE_TAG,
    timestamp: new Date().toISOString(),
  });
}
