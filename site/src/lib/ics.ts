// Arquivo de agenda (.ics, RFC 5545) com os prazos de um edital. Só roda no build.
import type { Etapa } from "./status.ts";

interface EditalAgenda {
  id: string;
  titulo: string;
  orgao: string;
  atualizado_em: string;
  etapas: Etapa[];
}

const escapar = (s: string) => s.replace(/[\\;,]/g, "\\$&").replace(/\r?\n/g, "\\n");
const compacta = (iso: string) => iso.replaceAll("-", "");
const diaSeguinte = (iso: string) =>
  new Date(Date.parse(`${iso}T00:00:00Z`) + 86_400_000).toISOString().slice(0, 10);

// O padrão limita cada linha a 75 bytes; a continuação começa com um espaço.
function dobrar(linha: string): string {
  const partes = [""];
  for (const letra of linha) {
    if (Buffer.byteLength(partes.at(-1) + letra) > 75) partes.push(" ");
    partes[partes.length - 1] += letra;
  }
  return partes.join("\r\n");
}

export function gerarIcs(e: EditalAgenda, endereco: string, hoje: string): string {
  const criado = new Date(e.atualizado_em).toISOString().replace(/[-:]|\.\d+/g, "");
  const eventos = e.etapas.flatMap((etapa, i) => {
    if (etapa.data < hoje) return [];
    const nome = e.etapas.length > 1 ? ` (${etapa.nome.toLowerCase()})` : "";
    return [
      "BEGIN:VEVENT",
      `UID:${e.id}-${i}@radar-editais`,
      `DTSTAMP:${criado}`,
      `DTSTART;VALUE=DATE:${compacta(etapa.data)}`,
      `DTEND;VALUE=DATE:${compacta(diaSeguinte(etapa.data))}`,
      `SUMMARY:${escapar(`Prazo${nome}: ${e.titulo}`)}`,
      `DESCRIPTION:${escapar(`${e.orgao}\n${endereco}\nConfira sempre o edital oficial: a data pode mudar.`)}`,
      `URL:${endereco}`,
      "END:VEVENT",
    ];
  });
  return ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Radar de Editais//PT-BR", ...eventos, "END:VCALENDAR", ""]
    .map(dobrar)
    .join("\r\n");
}
