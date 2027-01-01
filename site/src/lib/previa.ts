// Imagem de prévia de um edital (Open Graph), para quando o link é mandado a alguém: a cena
// do site com o título, o órgão e a data. As redes guardam a imagem por semanas: nada aqui
// pode envelhecer, como o estado ou quantos dias faltam.
import { resolve } from "node:path";

import sharp from "sharp";

import { aberturas, raios } from "./radar.ts";
import { blocoData, DIAS_ENCERRANDO, textoPrazo, type DadosStatus } from "./status.ts";

const [L, A, MARGEM] = [1200, 630, 72];
const RAIO = 280; // o disco nasce na base, à direita
const MENTA = "#cfe6db";
// Os pontos do disco são desenho, sempre os mesmos: dias até o prazo de um mês qualquer.
const DIAS = [5, 6, 12, 14, 21, 25, 28, 30, 42, 42, 45, 45, 49, 52, 52, 52, 54, 56, 59, 60, 61, 62, 63, 70, 83, 88, 89, 89, 90, 98, 117, 119, 150, 181];

// A Archivo do site em duas formas fixas, só com as letras do português: o sharp não lê a
// variável. Feitas com fonttools (docs/design/DESIGN.md, "Arquivos").
const FONTES = { larga: "Radar Larga", texto: "Radar Texto" };

export function texto(conteudo: string, fonte: keyof typeof FONTES, px: number, cor = "#fff", width = L - 2 * MARGEM) {
  const seguro = conteudo.replace(/\p{Cc}/gu, " ").replace(/&/g, "&amp;").replace(/</g, "&lt;");
  return sharp({
    text: {
      text: `<span foreground="${cor}" letter_spacing="${fonte === "larga" ? Math.round(-0.02 * px * 1024) : 0}">${seguro}</span>`,
      font: `${FONTES[fonte]} ${px}`,
      fontfile: resolve(`src/fontes/archivo-${fonte}.ttf`),
      dpi: 72, // um ponto é um pixel
      rgba: true,
      width,
      wrap: "word-char", // palavra maior que a linha quebra, em vez de passar da imagem
      spacing: Math.round(px * 0.04),
    },
  })
    .png()
    .toBuffer({ resolveWithObject: true });
}

const ENTRELINHA = 1.13;

const encurtar = (t: string, max: number) => (t.length <= max ? t : t.slice(0, max).replace(/[\s,–-]*\S*$/, "") + "…");

// A maior letra em que o título cabe; se nem na menor couber em três linhas, perde o fim.
// As linhas saem equilibradas, como o text-wrap: balance do site.
export async function tituloDaPrevia(conteudo: string) {
  const desenhar = async (parte: number, px: number, t: string) => {
    const { data, info } = await texto(t, "larga", px, "#fff", Math.round((L - 2 * MARGEM) * parte));
    const linhas = Math.round(info.height / (px * ENTRELINHA)) || 1;
    return { data, px, linhas, altura: Math.round(linhas * px * ENTRELINHA) };
  };
  let t = encurtar(conteudo, 118);
  let melhor = await desenhar(1, 54, t);
  if (melhor.linhas > 2) melhor = await desenhar(1, 47, t);
  if (melhor.linhas > 3) melhor = await desenhar(1, 41, t);
  while (melhor.linhas > 3) melhor = await desenhar(1, 41, (t = encurtar(t, t.length - 8)));
  for (const parte of [0.9, 0.8, 0.7, 0.6]) {
    const outro = await desenhar(parte, melhor.px, t);
    if (outro.linhas > melhor.linhas) break;
    melhor = outro;
  }
  return melhor;
}

// O fundo é o mesmo em todas: as luzes do topo das páginas, o disco e a marca.
let fundo: Promise<Buffer> | undefined;
async function desenharFundo() {
  const [w, h, acima] = [2.6, 1.7, 1.2].map((n) => Math.round(n * RAIO));
  const mascara = `<svg width="${w}" height="${h}"><radialGradient id="m" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="1"
    gradientTransform="translate(${w / 2} ${acima}) scale(${w / 2} ${h * 0.71})"><stop offset=".6"/><stop offset="1" stop-opacity="0"/>
    </radialGradient><rect width="100%" height="100%" fill="url(#m)"/></svg>`;
  const aceso = await sharp(resolve("src/luz.avif"))
    .resize(w, h, { fit: "fill" })
    .composite([{ input: Buffer.from(mascara), blend: "dest-in" }])
    .png()
    .toBuffer();
  const disco = await sharp(aceso).extract({ left: 0, top: 0, width: w, height: acima }).toBuffer();
  const cena = `<svg width="${L}" height="${A}"><defs>
    <radialGradient id="a" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="1" gradientTransform="translate(96 -40) scale(700 420)">
      <stop stop-color="#0b614a" stop-opacity=".8"/><stop offset="1" stop-color="#0b614a" stop-opacity="0"/></radialGradient>
    <radialGradient id="b" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="1" gradientTransform="translate(${L - MARGEM - RAIO} 680) scale(760 460)">
      <stop stop-color="#0f7358" stop-opacity=".75"/><stop offset="1" stop-color="#0f7358" stop-opacity="0"/></radialGradient></defs>
    <rect width="100%" height="100%" fill="#05372a"/><rect width="100%" height="100%" fill="url(#a)"/><rect width="100%" height="100%" fill="url(#b)"/></svg>`;
  const marca = `<svg width="39" height="56" viewBox="14 8 59 84"><path fill="#fff" d="M14 8h16v84H14zM35 8a31 31 0 0 1 0 62V58a19 19 0 0 0 0-38zM35 75h21l17 17H51z"/><path fill="#ff9db8" d="M35 28a11 11 0 0 1 0 22z"/></svg>`;
  const t = aberturas(DIAS.map(String));
  const luz = (id: string, cor: string, miolo: number) =>
    `<radialGradient id="${id}"><stop offset="${miolo}" stop-color="#fff"/><stop offset=".17" stop-color="${cor}"/>
    <stop offset=".23" stop-color="${cor}" stop-opacity=".6"/><stop offset=".36" stop-color="${cor}" stop-opacity=".28"/>
    <stop offset=".62" stop-color="${cor}" stop-opacity=".08"/><stop offset="1" stop-color="${cor}" stop-opacity="0"/></radialGradient>`; // como .ponto, em Cena.astro
  const pontos = `<svg width="${L}" height="${A}">${luz("longe", MENTA, 0.09)}${luz("perto", "#ff8cae", 0.04)}${raios(DIAS)
    .map((f, i) => {
      const a = (t[i] * 84.6 * Math.PI) / 180;
      const [x, y] = [L - MARGEM - RAIO + Math.sin(a) * f * RAIO, A - Math.cos(a) * f * RAIO];
      return `<circle cx="${x}" cy="${y}" r="21" fill="url(#${DIAS[i] <= DIAS_ENCERRANDO ? "perto" : "longe"})"/>`;
    })
    .join("")}</svg>`;
  const nome = await texto("Radar de Editais", "larga", 32);
  return sharp(Buffer.from(cena))
    .composite([
      { input: disco, left: Math.round(L - MARGEM - RAIO - w / 2), top: A - acima },
      { input: Buffer.from(pontos), left: 0, top: 0 },
      { input: Buffer.from(marca), left: MARGEM, top: 52 },
      { input: nome.data, left: MARGEM + 58, top: 52 + Math.round((56 - nome.info.height) / 2) },
    ])
    .png()
    .toBuffer();
}

export async function previa(e: DadosStatus & { titulo: string; orgao: string }, hoje: string): Promise<Buffer> {
  const [dia, mes] = blocoData(e, hoje);
  const linhaPrazo = textoPrazo(e, hoje);
  const pxMes = dia ? 64 : 46;
  const [titulo, orgao, numero, nomeMes, prazo] = await Promise.all([
    tituloDaPrevia(e.titulo),
    texto(encurtar(e.orgao, 60), "texto", 30, MENTA),
    dia && texto(dia, "larga", 190),
    texto(mes, "larga", pxMes),
    linhaPrazo.toLowerCase() !== mes && texto(encurtar(linhaPrazo, 70), "texto", 28, MENTA, 500),
  ]);
  fundo ??= desenharFundo();
  const base = A - 118; // a linha em que a data se apoia
  const perna = /[gj]/.test(mes) ? Math.round(pxMes * 0.2) : 0; // "jan" e "ago" descem da linha
  const camadas = [
    { input: titulo.data, left: MARGEM, top: 146 },
    { input: orgao.data, left: MARGEM, top: 146 + titulo.altura + 14 },
    { input: nomeMes.data, left: MARGEM + (numero ? numero.info.width + 18 : 0), top: base - nomeMes.info.height + perna },
  ];
  if (prazo) camadas.push({ input: prazo.data, left: MARGEM, top: base + 26 });
  if (numero) camadas.push({ input: numero.data, left: MARGEM, top: base - numero.info.height });
  return sharp(await fundo).composite(camadas).jpeg({ quality: 84, mozjpeg: true }).toBuffer();
}
