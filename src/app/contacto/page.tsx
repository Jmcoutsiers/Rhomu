import type { Metadata } from "next";
import Image from "next/image";
import {
  ArrowUpRight,
  Building2,
  MessageCircle,
  Sparkles,
  Truck,
} from "lucide-react";
import { siteConfig } from "@/config/site";
import { buildWhatsAppUrl } from "@/lib/format";

export const metadata: Metadata = {
  title: "Contacto & Diseño Personalizado",
  description:
    "Adaptamos dimensiones, colores o creamos un diseño exclusivo en nuestro taller. Escribinos directo por WhatsApp.",
};

const WHATSAPP_CHANNELS = [
  {
    id: "personalizado",
    icon: Sparkles,
    eyebrow: "A medida",
    title: "Diseño personalizado",
    description:
      "Adaptamos dimensiones, proporciones y paleta de colores, o desarrollamos una pieza exclusiva pensada para tu espacio.",
    cta: "Consultar por un diseño a medida",
    message:
      "Hola! Quiero consultar por un diseño personalizado / a medida para mi espacio.",
  },
  {
    id: "mayorista",
    icon: Building2,
    eyebrow: "Profesionales",
    title: "Arquitectura, interiorismo y mayoristas",
    description:
      "Acompañamos estudios de arquitectura, locales gastronómicos, hoteles y proyectos en serie con condiciones especiales.",
    cta: "Hablar sobre mi proyecto",
    message:
      "Hola! Me comunico por un proyecto de arquitectura / interiorismo o compra mayorista.",
  },
  {
    id: "asesoramiento",
    icon: Truck,
    eyebrow: "Atención directa",
    title: "Asesoramiento sobre piezas y envíos",
    description:
      "Te ayudamos a elegir el tamaño ideal según tu ambiente, coordinamos acabados, cuotas y envíos seguros a todo el país.",
    cta: "Hacer una consulta general",
    message:
      "Hola! Quisiera recibir asesoramiento sobre las piezas del catálogo y envíos.",
  },
] as const;

export default function ContactPage() {
  return (
    <>
      <section className="bg-[#F4EFE6] py-14 sm:py-18">
        <div className="container-site max-w-3xl text-center">
          <p className="text-[12px] uppercase tracking-[0.14em] text-[#55534E]">
            Atención directa desde el taller
          </p>
          <h1 className="font-editorial text-[44px] sm:text-[60px] text-[#22211F] leading-[1.05] mt-2.5">
            Hablemos de tu espacio
          </h1>
          <p className="mt-4 text-[15px] text-[#3F3E3B] leading-relaxed max-w-xl mx-auto">
            Elegí el motivo de tu consulta y te respondemos directamente por
            WhatsApp, sin formularios largos ni esperas.
          </p>
          <div className="mt-7 flex justify-center">
            <a
              href={buildWhatsAppUrl(
                "Hola! Quiero hacer una consulta sobre Rhomu."
              )}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-2.5 bg-[#141414] hover:bg-[#333333] text-white text-[14px] font-medium px-7 py-3.5 transition-colors"
            >
              <MessageCircle className="w-4 h-4" strokeWidth={1.7} />
              <span>Escribir ahora por WhatsApp</span>
            </a>
          </div>
        </div>
      </section>

      <section id="personalizado" className="py-14 sm:py-16 bg-white">
        <div className="container-site grid grid-cols-1 lg:grid-cols-12 gap-12 items-start">
          <div className="lg:col-span-7 space-y-4">
            <div className="pb-2">
              <p className="text-[11.5px] uppercase tracking-[0.14em] text-[#777777]">
                Canales de WhatsApp
              </p>
              <h2 className="font-editorial text-[34px] sm:text-[38px] text-[#141414] mt-1">
                ¿En qué te podemos ayudar?
              </h2>
            </div>

            <div className="space-y-4">
              {WHATSAPP_CHANNELS.map((item) => {
                const Icon = item.icon;
                return (
                  <a
                    key={item.id}
                    href={buildWhatsAppUrl(item.message)}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="group block border border-[#E7E4DE] hover:border-[#141414] bg-white hover:bg-[#FAF8F4] p-6 transition-all duration-200"
                  >
                    <div className="flex items-start justify-between gap-4">
                      <div className="flex items-start gap-4">
                        <span className="w-10 h-10 bg-[#F4EFE6] text-[#1C1C1C] flex items-center justify-center shrink-0 mt-0.5">
                          <Icon className="w-[18px] h-[18px]" strokeWidth={1.5} />
                        </span>
                        <div className="space-y-1.5">
                          <p className="text-[11px] uppercase tracking-[0.13em] text-[#7A756C]">
                            {item.eyebrow}
                          </p>
                          <h3 className="font-editorial text-[26px] sm:text-[28px] text-[#141414] leading-tight">
                            {item.title}
                          </h3>
                          <p className="text-[14px] text-[#555555] leading-relaxed">
                            {item.description}
                          </p>
                          <span className="inline-flex items-center gap-1.5 pt-2 text-[13.5px] font-medium text-[#141414] group-hover:underline underline-offset-4">
                            <MessageCircle className="w-3.5 h-3.5 text-[#1B8A45]" strokeWidth={1.8} />
                            <span>{item.cta}</span>
                          </span>
                        </div>
                      </div>
                      <ArrowUpRight
                        className="w-5 h-5 text-[#888888] group-hover:text-[#141414] group-hover:translate-x-0.5 group-hover:-translate-y-0.5 transition-all shrink-0 mt-1"
                        strokeWidth={1.5}
                      />
                    </div>
                  </a>
                );
              })}
            </div>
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

            <div className="bg-[#F6F6F6] p-6 sm:p-7 space-y-3.5">
              <p className="text-[11px] uppercase tracking-[0.14em] text-[#777777]">
                Nuestro taller
              </p>
              <h3 className="font-editorial text-[30px] text-[#141414] leading-tight">
                Fabricación propia
              </h3>
              <p className="text-[14px] text-[#555555] leading-relaxed">
                Cada luminaria nace desde cero en nuestro taller en{" "}
                {siteConfig.brand.city}. Trabajamos a demanda y en series cortas
                para cuidar cada capa, proporción y terminación.
              </p>
              <div className="pt-2 border-t border-[#E6E6E6] space-y-1 text-[13.5px] text-[#333333]">
                <p>Email: {siteConfig.brand.email}</p>
                <p>Envíos seguros a todo el país</p>
              </div>
              <a
                href={buildWhatsAppUrl(
                  "Hola! Quiero hablar directo con el taller."
                )}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center justify-center gap-2 w-full mt-2 bg-[#141414] hover:bg-[#333333] text-white text-[13.5px] font-medium px-5 py-3 transition-colors"
              >
                <MessageCircle className="w-4 h-4" strokeWidth={1.7} />
                <span>Hablar directo por WhatsApp</span>
              </a>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
