import { NextRequest, NextResponse } from "next/server";
import { saveNewsletterSubscription } from "@/lib/repositories/lead.repository";

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const email = typeof body?.email === "string" ? body.email.trim() : "";

    if (!email || !EMAIL_REGEX.test(email)) {
      return NextResponse.json(
        { error: "Ingresá un email válido." },
        { status: 400 }
      );
    }

    const result = await saveNewsletterSubscription({
      email,
      source: typeof body?.source === "string" ? body.source : "home",
    });

    return NextResponse.json(
      {
        ok: true,
        alreadySubscribed: result.alreadySubscribed,
        message: result.alreadySubscribed
          ? "Este email ya está suscripto a nuestras novedades."
          : "¡Gracias por suscribirte! Pronto vas a recibir nuestras novedades.",
      },
      { status: result.alreadySubscribed ? 200 : 201 }
    );
  } catch (error) {
    console.error("[POST /api/newsletter]", error);
    return NextResponse.json(
      { error: "No pudimos procesar tu suscripción. Intentá nuevamente." },
      { status: 500 }
    );
  }
}
