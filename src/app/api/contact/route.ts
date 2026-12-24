import { NextRequest, NextResponse } from "next/server";
import { saveContactInquiry } from "@/lib/repositories/lead.repository";

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const name = typeof body?.name === "string" ? body.name.trim() : "";
    const email = typeof body?.email === "string" ? body.email.trim() : "";
    const message = typeof body?.message === "string" ? body.message.trim() : "";

    if (!name || name.length < 2) {
      return NextResponse.json(
        { error: "Por favor ingresá tu nombre." },
        { status: 400 }
      );
    }

    if (!email || !EMAIL_REGEX.test(email)) {
      return NextResponse.json(
        { error: "Por favor ingresá un email válido." },
        { status: 400 }
      );
    }

    if (!message || message.length < 10) {
      return NextResponse.json(
        { error: "Contanos un poco más sobre tu proyecto o consulta." },
        { status: 400 }
      );
    }

    const entry = await saveContactInquiry({
      name,
      email,
      phone: typeof body?.phone === "string" ? body.phone.trim() : undefined,
      projectType:
        body?.projectType === "mayorista" ||
        body?.projectType === "consulta-general"
          ? body.projectType
          : "personalizado",
      dimensions:
        typeof body?.dimensions === "string"
          ? body.dimensions.trim()
          : undefined,
      message,
    });

    return NextResponse.json(
      {
        ok: true,
        id: entry.id,
        message: "Recibimos tu consulta. Te respondemos a la brevedad desde el taller.",
      },
      { status: 201 }
    );
  } catch (error) {
    console.error("[POST /api/contact]", error);
    return NextResponse.json(
      { error: "No pudimos enviar tu consulta. Probá también por WhatsApp." },
      { status: 500 }
    );
  }
}
