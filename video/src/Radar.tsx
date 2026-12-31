// O radar em 12 s: o meio-disco aparece, a varredura marca os prazos, os dias
// passam e, no fim, o meio-disco gira e vira a barriga do R da marca.
import type { CSSProperties, ReactNode } from "react";
import { AbsoluteFill, Easing, interpolate, Sequence, useCurrentFrame, useVideoConfig } from "remotion";

import { aberturas, distancia, raios } from "../../site/src/lib/radar";
import { DIAS } from "./dias";

const COR = { mata: "#05372a", rosa: "#ff9db8", menta: "#cfe6db" };
const FAIXAS: [number, string][] = [[180, "#064534"], [90, "#08523e"], [30, "#0b614a"], [7, "#0f7358"]];
const RAIO = 400;
const ABERTURAS = aberturas(DIAS.map(String));
const suave = Easing.bezier(0.16, 1, 0.3, 1);
const fixo = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const largo: CSSProperties = { fontStretch: "118%", fontWeight: 700, letterSpacing: "-0.02em", lineHeight: 1.06 };

// Tempos em segundos
const T = { varre: 3, passa: 6.4, vira: 9.4 };

const Frase = ({ children }: { children: ReactNode }) => {
  const f = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  return (
    <div
      style={{
        ...largo,
        position: "absolute",
        top: 88,
        left: 80,
        right: 80,
        textAlign: "center",
        textWrap: "balance",
        fontSize: 76,
        color: "#fff",
        opacity: interpolate(f, [0, 0.4 * fps, durationInFrames - 0.25 * fps, durationInFrames], [0, 1, 1, 0], fixo),
      }}
    >
      {children}
    </div>
  );
};

const Pontos = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const dia = interpolate(f, [T.passa * fps, (T.vira - 0.2) * fps], [0, 62], { ...fixo, easing: Easing.inOut(Easing.quad) });
  const raio = raios(DIAS.map((dias) => Math.max(dias - dia, dias / 1e6))); // vencido, cada dia segue em fileiras
  return (
    <>
      {DIAS.map((dias, i) => {
        const falta = dias - dia;
        const t = ABERTURAS[i];
        const r = raio[i] * interpolate(falta, [-4, 0], [0.5, 1], fixo) * RAIO;
        const a = t * 0.94 * (Math.PI / 2);
        const acende = (T.varre + 0.25 + (t + 1) * 0.75) * fps;
        const perto = falta <= 7;
        const tam = perto ? 15 : 12;
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: 640 + Math.sin(a) * r - tam / 2,
              top: 720 - Math.cos(a) * r - tam / 2,
              width: tam,
              height: tam,
              borderRadius: "50%",
              background: perto ? COR.rosa : COR.menta,
              opacity:
                interpolate(falta, [-3, 0], [0, 1], fixo) *
                interpolate(f, [(T.vira - 0.1) * fps, (T.vira + 0.25) * fps], [1, 0], fixo),
              scale: String(interpolate(f, [acende, acende + 0.35 * fps], [0, 1], { ...fixo, easing: suave })),
            }}
          />
        );
      })}
      <div
        style={{
          ...largo,
          position: "absolute",
          left: 540,
          width: 200,
          bottom: 12,
          textAlign: "center",
          fontSize: 22,
          color: COR.mata,
          opacity: interpolate(f, [0.9 * fps, 1.2 * fps, (T.vira - 0.1) * fps, (T.vira + 0.15) * fps], [0, 1, 1, 0], fixo),
        }}
      >
        {dia < 1 ? "hoje" : `+${Math.round(dia)} dias`}
      </div>
    </>
  );
};

const Varredura = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <div
      style={{
        position: "absolute",
        left: 640 - RAIO,
        top: 720 - RAIO,
        width: 2 * RAIO,
        height: 2 * RAIO,
        borderRadius: "50%",
        background: "conic-gradient(rgb(207 230 219 / 0.22) 0 16deg, transparent 0)",
        rotate: interpolate(f, [T.varre * fps, (T.varre + 1.8) * fps], ["-110deg", "95deg"], fixo),
      }}
    />
  );
};

// Medidas da marca: as mesmas de site/src/components/Marca.astro
const Disco = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const vira = interpolate(f, [T.vira * fps, (T.vira + 1) * fps], [0, 1], { ...fixo, easing: Easing.inOut(Easing.cubic) });
  const chega = (i: number) =>
    interpolate(f, [(0.1 + i * 0.12) * fps, (0.9 + i * 0.12) * fps], [0, 1], { ...fixo, easing: suave });
  const entre = (a: number, b: number) => a + (b - a) * vira;
  const meio = (r: number) => `M${-r} 0A${r} ${r} 0 0 1 ${r} 0Z`;
  const pecas = interpolate(f, [(T.vira + 0.65) * fps, (T.vira + 1.25) * fps], [0, 1], { ...fixo, easing: suave });
  return (
    <svg width={1280} height={720} style={{ position: "absolute" }}>
      <g transform={`translate(${entre(640, 317)} ${entre(720, 294)}) rotate(${90 * vira})`}>
        {FAIXAS.map(([dias, cor], i) => (
          <path key={dias} d={meio(entre(distancia(dias) * RAIO, 99) * chega(FAIXAS.length - i))} fill={cor} opacity={1 - vira} />
        ))}
        <path d={`${meio(99)}M-61 0A61 61 0 0 1 61 0Z`} fillRule="evenodd" fill="#fff" opacity={interpolate(vira, [0.6, 1], [0, 1], fixo)} />
        <path d={meio(entre(0.17 * RAIO, 35) * chega(0))} fill={COR.rosa} />
      </g>
      <g fill="#fff" transform="translate(205 169.200) scale(3.2)" opacity={pecas}>
        <path d="M14 8h16v84H14z" transform={`translate(0 ${-12 * (1 - pecas)})`} />
        <path d="M35 75h21l17 17H51z" transform={`translate(0 ${12 * (1 - pecas)})`} />
      </g>
    </svg>
  );
};

const Assinatura = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <div style={{ opacity: interpolate(f, [0, 0.4 * fps], [0, 1], fixo) }}>
      <div style={{ ...largo, position: "absolute", left: 480, top: 212, fontSize: 112, lineHeight: 1, color: "#fff" }}>
        Radar de
        <br />
        Editais
      </div>
      <div style={{ position: "absolute", left: 0, right: 0, top: 560, textAlign: "center", fontSize: 44, color: COR.menta }}>
        netolz.github.io/radar-editais
      </div>
    </div>
  );
};

export const Radar = () => {
  const { fps, durationInFrames } = useVideoConfig();
  const cena = (de: number, ate: number) => ({ from: Math.round(de * fps), durationInFrames: Math.round((ate - de) * fps) });
  return (
    <AbsoluteFill style={{ background: COR.mata, fontFamily: "Archivo", overflow: "hidden" }}>
      <Disco />
      <Sequence name="Varredura" durationInFrames={Math.round(T.passa * fps)}>
        <Varredura />
      </Sequence>
      <Sequence name="Pontos">
        <Pontos />
      </Sequence>
      <Sequence name="Frase 1" {...cena(0.3, T.varre)}>
        <Frase>Todo edital tem um último dia</Frase>
      </Sequence>
      <Sequence name="Frase 2" {...cena(T.varre, T.passa)}>
        <Frase>O radar lê as fontes oficiais e marca cada prazo</Frase>
      </Sequence>
      <Sequence name="Frase 3" {...cena(T.passa, T.vira)}>
        <Frase>O que fecha primeiro aparece primeiro</Frase>
      </Sequence>
      <Sequence name="Assinatura" from={Math.round((T.vira + 1.1) * fps)} durationInFrames={durationInFrames}>
        <Assinatura />
      </Sequence>
    </AbsoluteFill>
  );
};
