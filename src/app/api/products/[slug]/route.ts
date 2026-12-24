import { NextResponse } from "next/server";
import { getProductRepository } from "@/lib/repositories/product.repository";

interface RouteParams {
  params: Promise<{ slug: string }>;
}

export async function GET(_request: Request, { params }: RouteParams) {
  try {
    const { slug } = await params;
    const repo = getProductRepository();
    const product = await repo.findBySlug(slug);

    if (!product) {
      return NextResponse.json(
        { error: "Producto no encontrado." },
        { status: 404 }
      );
    }

    return NextResponse.json({ data: product });
  } catch (error) {
    console.error("[GET /api/products/[slug]]", error);
    return NextResponse.json(
      { error: "Error al consultar el producto." },
      { status: 500 }
    );
  }
}
