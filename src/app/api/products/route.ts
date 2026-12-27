import { NextRequest, NextResponse } from "next/server";
import { getProductRepository } from "@/lib/repositories/product.repository";
import type { ProductSortOption } from "@/types/product";

export async function GET(request: NextRequest) {
  try {
    const { searchParams } = new URL(request.url);
    const category = searchParams.get("category") ?? undefined;
    const subcategory = searchParams.get("subcategory") ?? undefined;
    const collectionParam =
      searchParams.get("collection") ?? searchParams.get("coleccion");
    const collection =
      collectionParam === "estrenos" || collectionParam === "populares"
        ? collectionParam
        : undefined;
    const query = searchParams.get("q") ?? undefined;
    const featuredParam = searchParams.get("featured");
    const sortParam = (searchParams.get("sort") ?? "featured") as ProductSortOption;
    const limitParam = searchParams.get("limit");

    const repo = getProductRepository();
    const products = await repo.findMany({
      category,
      subcategory,
      collection,
      query,
      featured:
        featuredParam === "true"
          ? true
          : featuredParam === "false"
            ? false
            : undefined,
      sort: sortParam,
      limit: limitParam ? Number(limitParam) : undefined,
    });

    return NextResponse.json({
      data: products,
      meta: {
        total: products.length,
        source: process.env.DATA_SOURCE ?? "mock",
      },
    });
  } catch (error) {
    console.error("[GET /api/products]", error);
    return NextResponse.json(
      { error: "No se pudieron obtener los productos." },
      { status: 500 }
    );
  }
}
