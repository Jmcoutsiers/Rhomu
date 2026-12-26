import { NextRequest, NextResponse } from "next/server";
import { getDb } from "@/lib/db";

export const dynamic = "force-dynamic";

/**
 * Cron diario (Vercel Hobby: vercel.json) para evitar la pausa de 7 días
 * del plan gratuito de Supabase en Etapa 2. Protegido con CRON_SECRET.
 */
export async function GET(request: NextRequest) {
  const expectedSecret = process.env.CRON_SECRET;
  if (!expectedSecret) {
    return NextResponse.json(
      { error: "CRON_SECRET no configurado en el servidor." },
      { status: 503 }
    );
  }

  const authHeader = request.headers.get("authorization");
  if (authHeader !== `Bearer ${expectedSecret}`) {
    return NextResponse.json({ error: "No autorizado." }, { status: 401 });
  }

  if ((process.env.DATA_SOURCE ?? "mock") !== "database") {
    return NextResponse.json({
      ok: true,
      mode: "mock",
      skipped: true,
      timestamp: new Date().toISOString(),
    });
  }

  try {
    const sql = getDb();
    await sql`SELECT 1 AS alive`;
    return NextResponse.json({
      ok: true,
      mode: "database",
      timestamp: new Date().toISOString(),
    });
  } catch (error) {
    console.error("[GET /api/cron/keep-alive]", error);
    return NextResponse.json(
      { ok: false, error: "Falló la verificación contra PostgreSQL." },
      { status: 500 }
    );
  }
}
