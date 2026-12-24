import type { Metadata } from "next";
import Image from "next/image";
import { siteConfig } from "@/config/site";
import { buildWhatsAppUrl } from "@/lib/format";
import { ContactForm } from "@/components/contact/ContactForm";

export const metadata: Metadata = {
  title: "Contacto & Diseño Personalizado",
  description:
    "Adaptamos dimensiones, colores o creamos un diseño exclusivo en nuestro taller.",
};

export default function ContactPage() {
  return (
    <>
      <section className="bg-[#F4EFE6] py-14 sm:py-16">
        <div className="container-site max-w-3xl text-center">
          <p className="text-[12px] uppercase tracking-[0.12em] text-[#55534E]">
            Nuestro taller
          </p>
          <h1 className="font-editorial text-[44px] sm:text-[58px] text-[#22211F] leading-[1.06] mt-2">
            Diseño personalizado
          </h1>
          <p className="mt-4 text-[15px] text-[#3F3E3B] leading-relaxed">
            Adaptamos dimensiones, colores o creamos una pieza exclusiva para tu
            espacio, estudio de arquitectura o proyecto gastronómico.
          </p>
        </div>
      </section>

      <section id="personalizado" className="py-14 sm:py-16 bg-white">
        <div className="container-site grid grid-cols-1 lg:grid-cols-12 gap-12 items-start">
          <div className="lg:col-span-7">
            <h2 className="font-editorial text-[34px] text-[#141414] mb-6">
              Escribinos tu consulta
            </h2>
            <ContactForm />
          </div>

          <div id="taller" className="lg:col-span-5 space-y-6">
            <div className="relative aspect-[4/3] w-full overflow-hidden bg-[#EFEFEF]">
              <Image
                src="/images/categories/cat-taller.jpg"
                alt="Textura de impresión 3D en nuestro taller"
                fill
                sizes="(max-width: 1024px) 100vw, 40vw"
                className="object-cover"
              />
            </div>

            <div className="bg-[#F6F6F6] p-6 space-y-3">
              <h3 className="font-editorial text-[28px] text-[#141414]">
                Fabricación propia
              </h3>
              <p className="text-[14px] text-[#555555] leading-relaxed">
                Cada luminaria nace desde cero en nuestro taller en{" "}
                {siteConfig.brand.city}. Trabajamos por demanda y en series
                cortas para cuidar cada capa y terminación.
              </p>
              <div className="pt-2 space-y-1 text-[13.5px] text-[#333333]">
                <p>Email: {siteConfig.brand.email}</p>
                <p>Envíos a todo el país</p>
              </div>
              <a
                href={buildWhatsAppUrl(
                  "Hola! Quiero consultar por un diseño personalizado."
                )}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-block mt-2 bg-[#141414] hover:bg-[#333333] text-white text-[13.5px] px-5 py-2.5 transition-colors"
              >
                Hablar directo por WhatsApp
              </a>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
