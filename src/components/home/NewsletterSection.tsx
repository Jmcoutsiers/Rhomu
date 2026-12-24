"use client";

import { useState, type FormEvent } from "react";

export function NewsletterSection() {
  const [email, setEmail] = useState("");
  const [status, setStatus] = useState<"idle" | "loading" | "success" | "error">(
    "idle"
  );
  const [feedback, setFeedback] = useState("");

  async function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setStatus("loading");
    setFeedback("");

    try {
      const res = await fetch("/api/newsletter", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, source: "home" }),
      });

      const data = await res.json();

      if (!res.ok) {
        setStatus("error");
        setFeedback(data.error ?? "Revisá tu email e intentá nuevamente.");
        return;
      }

      setStatus("success");
      setFeedback(data.message);
      setEmail("");
    } catch {
      setStatus("error");
      setFeedback("No pudimos conectar con el servidor. Intentá nuevamente.");
    }
  }

  return (
    <section className="w-full bg-white py-16 sm:py-20">
      <div className="container-site text-center">
        <h2 className="font-editorial text-[34px] sm:text-[42px] text-[#222222] leading-[1.12]">
          Suscribite al newsletter
        </h2>
        <p className="mt-3 text-[14.5px] text-[#444444]">
          Recibí ofertas exclusivas y novedades directamente en tu email.
        </p>

        <form
          onSubmit={handleSubmit}
          className="mt-7 mx-auto max-w-[410px] flex border border-[#333333] rounded-[4px] overflow-hidden bg-white focus-within:ring-1 focus-within:ring-[#141414]"
          noValidate
        >
          <label htmlFor="newsletter-email" className="sr-only">
            Tu email
          </label>
          <input
            id="newsletter-email"
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="Tu email"
            className="flex-1 min-w-0 px-4 py-3 text-[14px] text-[#1c1c1c] placeholder:text-[#888888] focus:outline-none"
          />
          <button
            type="submit"
            disabled={status === "loading"}
            className="px-6 py-3 text-[14px] text-[#222222] border-l border-[#333333] hover:bg-[#141414] hover:text-white transition-colors cursor-pointer disabled:opacity-50 shrink-0"
          >
            {status === "loading" ? "..." : "Enviar"}
          </button>
        </form>

        {feedback && (
          <p
            className={`mt-3 text-[13px] ${
              status === "error" ? "text-[#B4381A]" : "text-[#2E6B3E]"
            }`}
            role="status"
          >
            {feedback}
          </p>
        )}
      </div>
    </section>
  );
}
