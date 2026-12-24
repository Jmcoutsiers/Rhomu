"use client";

import { useState, type FormEvent } from "react";

export function ContactForm() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [projectType, setProjectType] = useState<
    "personalizado" | "mayorista" | "consulta-general"
  >("personalizado");
  const [dimensions, setDimensions] = useState("");
  const [message, setMessage] = useState("");
  const [status, setStatus] = useState<"idle" | "loading" | "success" | "error">(
    "idle"
  );
  const [feedback, setFeedback] = useState("");

  async function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setStatus("loading");
    setFeedback("");

    try {
      const res = await fetch("/api/contact", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name,
          email,
          phone,
          projectType,
          dimensions,
          message,
        }),
      });
      const data = await res.json();

      if (!res.ok) {
        setStatus("error");
        setFeedback(data.error ?? "Revisá los campos e intentá nuevamente.");
        return;
      }

      setStatus("success");
      setFeedback(data.message);
      setName("");
      setEmail("");
      setPhone("");
      setDimensions("");
      setMessage("");
    } catch {
      setStatus("error");
      setFeedback("No pudimos enviar el formulario. Escribinos por WhatsApp.");
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-5" noValidate>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label
            htmlFor="contact-name"
            className="block text-[13px] text-[#333333] mb-1.5"
          >
            Nombre *
          </label>
          <input
            id="contact-name"
            type="text"
            required
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Tu nombre"
            className="w-full border border-[#CCCCCC] px-3.5 py-2.5 text-[14px] focus:outline-none focus:border-[#141414]"
          />
        </div>

        <div>
          <label
            htmlFor="contact-email"
            className="block text-[13px] text-[#333333] mb-1.5"
          >
            Email *
          </label>
          <input
            id="contact-email"
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="nombre@email.com"
            className="w-full border border-[#CCCCCC] px-3.5 py-2.5 text-[14px] focus:outline-none focus:border-[#141414]"
          />
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label
            htmlFor="contact-phone"
            className="block text-[13px] text-[#333333] mb-1.5"
          >
            WhatsApp / Teléfono
          </label>
          <input
            id="contact-phone"
            type="tel"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            placeholder="+54 9 11 ..."
            className="w-full border border-[#CCCCCC] px-3.5 py-2.5 text-[14px] focus:outline-none focus:border-[#141414]"
          />
        </div>

        <div>
          <label
            htmlFor="contact-type"
            className="block text-[13px] text-[#333333] mb-1.5"
          >
            Tipo de consulta
          </label>
          <select
            id="contact-type"
            value={projectType}
            onChange={(e) =>
              setProjectType(
                e.target.value as
                  | "personalizado"
                  | "mayorista"
                  | "consulta-general"
              )
            }
            className="w-full border border-[#CCCCCC] px-3.5 py-2.5 text-[14px] bg-white focus:outline-none focus:border-[#141414]"
          >
            <option value="personalizado">Diseño personalizado / a medida</option>
            <option value="mayorista">Proyecto arquitectura / mayorista</option>
            <option value="consulta-general">Consulta general</option>
          </select>
        </div>
      </div>

      <div>
        <label
          htmlFor="contact-dimensions"
          className="block text-[13px] text-[#333333] mb-1.5"
        >
          Medidas o colores estimados (opcional)
        </label>
        <input
          id="contact-dimensions"
          type="text"
          value={dimensions}
          onChange={(e) => setDimensions(e.target.value)}
          placeholder="Ej: Colgante 45 cm diámetro en tono marfil o terracota"
          className="w-full border border-[#CCCCCC] px-3.5 py-2.5 text-[14px] focus:outline-none focus:border-[#141414]"
        />
      </div>

      <div>
        <label
          htmlFor="contact-message"
          className="block text-[13px] text-[#333333] mb-1.5"
        >
          Contanos sobre tu espacio o idea *
        </label>
        <textarea
          id="contact-message"
          required
          rows={4}
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder="Describí el ambiente, cantidad de piezas o referencia que tengas en mente..."
          className="w-full border border-[#CCCCCC] px-3.5 py-2.5 text-[14px] focus:outline-none focus:border-[#141414]"
        />
      </div>

      <button
        type="submit"
        disabled={status === "loading"}
        className="bg-[#3D3D3D] hover:bg-[#141414] text-white text-[14px] px-7 py-3 transition-colors cursor-pointer disabled:opacity-50"
      >
        {status === "loading" ? "Enviando..." : "Enviar consulta"}
      </button>

      {feedback && (
        <p
          role="status"
          className={`text-[13.5px] ${
            status === "error" ? "text-[#B4381A]" : "text-[#2E6B3E]"
          }`}
        >
          {feedback}
        </p>
      )}
    </form>
  );
}
