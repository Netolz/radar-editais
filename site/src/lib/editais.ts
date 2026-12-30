// Lê ../data/editais.json (gravado pelo robô de coleta) no momento do build.
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";

import { calcularStatus, hojeSaoPaulo, type DadosStatus } from "./status";

export interface Etapa {
  nome: string;
  data: string;
}

export interface Documento {
  titulo: string;
  url: string;
}

export interface Divulgacao {
  fonte_id: string;
  nome: string;
  url: string;
  edital_id: string | null; // tem página própria no radar
}

export interface Edital {
  id: string;
  fonte_id: string;
  titulo: string;
  url: string;
  orgao: string;
  resumo: string | null;
  data_abertura: string | null;
  etapas: Etapa[];
  data_encerramento: string | null;
  prazo_texto: string | null;
  prazo_precisao: "dia" | "mes" | "indefinido";
  fluxo_continuo: boolean;
  status: string;
  abrangencia: string[];
  temas: string[];
  documentos: Documento[];
  coletado_em: string;
  atualizado_em: string;
  visto_pela_ultima_vez: string;
  coletas_ausente: number;
  tambem_divulgado_por?: Divulgacao[]; // falta nos dados gravados antes da fase 2
}

interface Arquivo {
  atualizado_em: string;
  total: number;
  editais: Edital[];
}

const JANELA_DIAS = 60;

// O build pode rodar de dentro de site/ (npm run build) ou da raiz do
// repositório (npx astro build --root site); RADAR_DADOS força outro arquivo.
export function lerArquivo(): Arquivo {
  const candidatos = [
    process.env.RADAR_DADOS,
    resolve(process.cwd(), "..", "data", "editais.json"),
    resolve(process.cwd(), "data", "editais.json"),
  ].filter((c): c is string => Boolean(c));
  const caminho = candidatos.find((c) => existsSync(c));
  if (!caminho) {
    throw new Error(
      `data/editais.json não encontrado (procurei em: ${candidatos.join(", ")}). ` +
        "Rode a coleta antes: python -m coleta rodar --todas",
    );
  }
  return JSON.parse(readFileSync(caminho, "utf-8")) as Arquivo;
}

export function dadosStatus(e: Edital): DadosStatus {
  return {
    etapas: e.etapas.map((x) => x.data),
    data_encerramento: e.data_encerramento,
    data_abertura: e.data_abertura,
    fluxo_continuo: e.fluxo_continuo,
    coletas_ausente: e.coletas_ausente,
  };
}

export function statusHoje(e: Edital): string {
  return calcularStatus(dadosStatus(e), hojeSaoPaulo());
}

export function formatarData(iso: string | null): string {
  if (!iso) return "";
  const [ano, mes, dia] = iso.split("-");
  return `${dia}/${mes}/${ano}`;
}

// Texto do prazo para mostrar (e para a prévia do link): nunca o status.
export function textoPrazo(e: Edital): string {
  if (e.fluxo_continuo) {
    return e.data_encerramento
      ? `Fluxo contínuo até ${formatarData(e.data_encerramento)}`
      : "Fluxo contínuo";
  }
  if (e.data_encerramento) {
    const etapa = e.etapas.find((x) => x.data === e.data_encerramento);
    const nome = etapa && e.etapas.length > 1 ? ` (${etapa.nome.toLowerCase()})` : "";
    return `Prazo: ${formatarData(e.data_encerramento)}${nome}`;
  }
  if (e.prazo_texto) {
    // "Data-limite ...: fim de março de 2027" -> "fim de março de 2027"
    const partes = e.prazo_texto.split(": ");
    const valor = partes.length > 1 ? partes.slice(1).join(": ") : e.prazo_texto;
    return `Prazo: ${valor} (sem dia exato)`;
  }
  return "Prazo não informado pela fonte";
}

// Lista da página inicial: abertos e encerrados dos últimos 60 dias.
// Ordem: prazo mais próximo primeiro; sem prazo e fluxo contínuo no fim.
export function listaPrincipal(editais: Edital[]) {
  const hoje = hojeSaoPaulo();
  const limite = new Date(Date.parse(`${hoje}T00:00:00Z`) - JANELA_DIAS * 86_400_000)
    .toISOString()
    .slice(0, 10);
  const comStatus = editais.map((e) => ({ e, status: statusHoje(e) }));
  const peso = (s: string) => (s === "sem prazo informado" ? 1 : s === "fluxo contínuo" ? 2 : 0);
  const ativos = comStatus
    .filter(({ status }) => !["encerrado", "retirado da fonte"].includes(status))
    .sort(
      (a, b) =>
        peso(a.status) - peso(b.status) ||
        (a.e.data_encerramento ?? "9999").localeCompare(b.e.data_encerramento ?? "9999") ||
        a.e.titulo.localeCompare(b.e.titulo, "pt-BR"),
    );
  const recentes = comStatus
    .filter(({ status }) => ["encerrado", "retirado da fonte"].includes(status))
    .filter(({ e }) => (e.data_encerramento ?? e.visto_pela_ultima_vez.slice(0, 10)) >= limite)
    .sort((a, b) => (b.e.data_encerramento ?? "").localeCompare(a.e.data_encerramento ?? ""));
  return { ativos, recentes };
}
