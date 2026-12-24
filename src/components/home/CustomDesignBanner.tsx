import Link from "next/link";

/**
 * Genera trazos paramétricos vectoriales inspirados en secciones 3D orgánicas
 * para replicar fielmente la estética editorial del banner "Diseño personalizado".
 */
function buildLeftLampPaths(): string[] {
  const paths: string[] = [];
  const cx = 220;
  const cy = 205;
  const ribCount = 74;

  for (let i = 0; i < ribCount; i++) {
    const t = i / (ribCount - 1);
    const angle = -Math.PI * 0.95 + t * Math.PI * 1.9;
    const lobe = 1 + 0.14 * Math.sin(3 * angle + 0.7) + 0.08 * Math.cos(5 * angle);

    // Punto en abertura superior orgánica
    const topX = cx - 44 + Math.cos(angle) * 42 * (0.9 + 0.12 * Math.sin(4 * angle));
    const topY = cy - 118 + Math.sin(angle) * 26 * (0.85 + 0.14 * Math.cos(3 * angle));

    // Punto de máxima barriga lateral
    const midX = cx + Math.cos(angle) * 158 * lobe;
    const midY = cy + 16 + Math.sin(angle) * 74 * lobe;

    // Punto inferior convergente
    const botX = cx + 8 + Math.cos(angle) * 74 * (0.85 + 0.12 * Math.sin(3 * angle));
    const botY = cy + 126 + Math.sin(angle) * 34 * lobe;

    paths.push(
      `M ${topX.toFixed(1)} ${topY.toFixed(1)} Q ${midX.toFixed(1)} ${midY.toFixed(1)} ${botX.toFixed(1)} ${botY.toFixed(1)}`
    );
  }
  return paths;
}

function buildTopAperturePath(): string {
  const points: string[] = [];
  const cx = 176;
  const cy = 87;
  const steps = 64;

  for (let i = 0; i <= steps; i++) {
    const a = (i / steps) * Math.PI * 2;
    const rx = 44 * (0.9 + 0.14 * Math.sin(4 * a + 0.3));
    const ry = 27 * (0.88 + 0.15 * Math.cos(3 * a));
    const x = cx + Math.cos(a) * rx;
    const y = cy + Math.sin(a) * ry;
    points.push(`${i === 0 ? "M" : "L"} ${x.toFixed(1)} ${y.toFixed(1)}`);
  }
  return `${points.join(" ")} Z`;
}

function buildRightSectionPaths(): { rays: string[]; innerRing: string; outerRing: string } {
  const cx = 695;
  const cy = 195;
  const count = 96;
  const rays: string[] = [];
  const innerPts: string[] = [];
  const outerPts: string[] = [];

  for (let i = 0; i <= count; i++) {
    const a = (i / count) * Math.PI * 2;
    const outerLobe =
      128 +
      26 * Math.sin(3 * a - 0.5) +
      14 * Math.cos(5 * a + 0.8) +
      6 * Math.sin(8 * a);
    const innerLobe = 48 + 10 * Math.sin(3 * a - 0.4) + 5 * Math.cos(4 * a);

    // Micro diente de sierra que recuerda las aletas impresas en 3D
    const ripple = i % 2 === 0 ? 5 : -3;

    const x1 = cx + Math.cos(a) * innerLobe;
    const y1 = cy + Math.sin(a) * innerLobe;
    const x2 = cx + Math.cos(a) * (outerLobe + ripple);
    const y2 = cy + Math.sin(a) * (outerLobe + ripple);

    if (i < count) {
      rays.push(`M ${x1.toFixed(1)} ${y1.toFixed(1)} L ${x2.toFixed(1)} ${y2.toFixed(1)}`);
    }
    innerPts.push(`${i === 0 ? "M" : "L"} ${x1.toFixed(1)} ${y1.toFixed(1)}`);
    outerPts.push(`${i === 0 ? "M" : "L"} ${x2.toFixed(1)} ${y2.toFixed(1)}`);
  }

  return {
    rays,
    innerRing: `${innerPts.join(" ")} Z`,
    outerRing: `${outerPts.join(" ")} Z`,
  };
}

export function CustomDesignBanner() {
  const leftPaths = buildLeftLampPaths();
  const topAperture = buildTopAperturePath();
  const rightSection = buildRightSectionPaths();

  return (
    <section className="pb-14 sm:pb-16 bg-white">
      <div className="container-site">
        <Link
          href="/contacto#personalizado"
          className="group relative block bg-[#F4EFE6] overflow-hidden px-6 sm:px-12 pt-8 sm:pt-12 pb-10 sm:pb-12 transition-colors hover:bg-[#EFE9DC]"
        >
          {/* Ilustración vectorial paramétrica de piezas orgánicas */}
          <div className="relative w-full max-w-[920px] mx-auto">
            <svg
              viewBox="0 0 920 390"
              className="w-full h-auto max-h-[360px] text-[#1c1c1c] transition-transform duration-700 group-hover:scale-[1.01]"
              fill="none"
              aria-hidden="true"
            >
              {/* Pieza izquierda: vista perspectiva volumétrica */}
              <g stroke="currentColor" strokeWidth="0.95" strokeOpacity="0.88">
                {leftPaths.map((d, idx) => (
                  <path key={`l-${idx}`} d={d} />
                ))}
                <path d={topAperture} fill="#F4EFE6" strokeWidth="1.15" />
              </g>

              {/* Pieza derecha: vista cenital / corte paramétrico */}
              <g stroke="currentColor" strokeWidth="0.9" strokeOpacity="0.88">
                {rightSection.rays.map((d, idx) => (
                  <path key={`r-${idx}`} d={d} />
                ))}
                <path d={rightSection.outerRing} strokeWidth="0.95" />
                <path d={rightSection.innerRing} fill="#F4EFE6" strokeWidth="1.1" />
              </g>
            </svg>

            {/* Tipografía superpuesta en la zona inferior del dibujo */}
            <div className="relative -mt-14 sm:-mt-20 text-center z-10 px-2">
              <h2 className="font-editorial text-[36px] sm:text-[54px] lg:text-[62px] text-[#353431] leading-[1.05]">
                Diseño personalizado
              </h2>
              <p className="mt-4 sm:mt-5 text-[13.5px] sm:text-[16px] text-[#2B2A28] max-w-[680px] mx-auto">
                Adaptamos dimensiones, colores o creamos un diseño exclusivo para
                tu espacio o proyecto.
              </p>
            </div>
          </div>
        </Link>
      </div>
    </section>
  );
}
