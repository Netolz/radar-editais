// Lê os arquivos de ../data (gravados pelo robô de coleta) no momento do build.
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";

import type { ItemLista } from "./filtros.ts";
import { calcularStatus, comparar, diasEntre, emAberto, encerramento, hojeSaoPaulo, type DadosStatus } from "./status.ts";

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

export interface Edital extends DadosStatus {
  id: string;
  fonte_id: string;
  titulo: string;
  url: string;
  orgao: string;
  resumo: string | null;
  valor_total: number | null;
  valor_por_projeto: number | null;
  tipo_apoio: string[];
  publico_alvo: string[];
  temas: string[];
  abrangencia: string[];
  documentos: Documento[];
  coletado_em: string;
  atualizado_em: string;
  visto_pela_ultima_vez: string;
  tambem_divulgado_por: Divulgacao[];
  novo: string | null; // calculado em lerArquivo
}

export interface SaudeFonte {
  nome: string;
  prioridade: "A" | "B" | "C";
  url: string;
  url_institucional?: string; // falta nos dados gravados antes da fase 3
  situacao: "ok" | "falha" | "zerada" | "incompleta";
  ultima_coleta_ok: string | null;
}

const JANELA_DIAS = 60;

const NOMES_TEMAS: Record<string, string> = {
  agro: "Agro",
  clima: "Clima",
  cti: "Ciência, tecnologia e inovação",
  cultura: "Cultura",
  educacao: "Educação",
  energia: "Energia",
  infraestrutura: "Infraestrutura",
  saude: "Saúde",
  seguranca: "Segurança",
  social: "Social",
  socioambiental: "Socioambiental",
};

export const nomeTema = (tema: string) => NOMES_TEMAS[tema] ?? tema;
export const nomeAbrangencia = (uf: string) => (uf === "nacional" ? "Nacional" : uf);

// O build pode rodar de dentro de site/ (npm run build) ou da raiz do
// repositório (npx astro build --root site); RADAR_DADOS força outra pasta.
function lerDados(arquivo: string) {
  const candidatos = [
    process.env.RADAR_DADOS && resolve(process.env.RADAR_DADOS, arquivo),
    resolve(process.cwd(), "..", "data", arquivo),
    resolve(process.cwd(), "data", arquivo),
  ].filter((c): c is string => Boolean(c));
  const caminho = candidatos.find((c) => existsSync(c));
  if (!caminho) {
    throw new Error(
      `data/${arquivo} não encontrado (procurei em: ${candidatos.join(", ")}). ` +
        "Rode a coleta antes: python -m coleta rodar --todas",
    );
  }
  return JSON.parse(readFileSync(caminho, "utf-8"));
}

// Só a escrita, nunca a palavra: travessão no lugar do hífen solto, "nº" com o ordinal
// certo e preso ao número, aspas curvas.
const arrumar = (texto: string) =>
  texto
    .replace(/\s+[-–—]\s+/g, "\u00a0– ")
    .replace(/\b(n)\.?[º°]\s*(?=\d)/gi, "$1º\u00a0")
    .replace(/"([^"]+)"/g, "“$1”")
    .replaceAll("ơ", "tí"); // letra trocada nos PDFs do CNPq

export function lerArquivo(): { atualizado_em: string; editais: Edital[] } {
  const arquivo = lerDados("editais.json");
  // Na primeira coleta de uma fonte, tudo é novo só para o radar.
  const primeira: Record<string, string> = {};
  for (const e of arquivo.editais) {
    const atual = primeira[e.fonte_id];
    if (!atual || e.coletado_em < atual) primeira[e.fonte_id] = e.coletado_em;
  }
  for (const e of arquivo.editais) {
    e.novo = e.coletado_em > primeira[e.fonte_id] ? e.coletado_em.slice(0, 10) : null;
    e.titulo = arrumar(e.titulo);
    e.resumo &&= arrumar(e.resumo);
  }
  return arquivo;
}

export function lerSaude(): Record<string, SaudeFonte> {
  return lerDados("saude_fontes.json").fontes;
}

export const dataHora = (iso: string) =>
  new Intl.DateTimeFormat("pt-BR", {
    dateStyle: "short",
    timeStyle: "short",
    timeZone: "America/Sao_Paulo",
  }).format(new Date(iso));

const OBJETIVO = /\b(?:(?:tem|têm|tendo) (?:por|como|o) (?:objeto|objetivo|finalidade|missão)(?: principal)?(?: de)?|objetiva)\s+|\bObjetivo:\s+/;

// Duas linhas de resumo na lista: começam pelo que o edital faz, e não pelo título que já
// está em cima. `antes` é o que ficou de fora, para a busca continuar achando.
export function trecho(titulo: string, resumo: string): { antes: string; texto: string } {
  const palavras = titulo.match(/[\p{L}\p{N}]+/gu) ?? [];
  const repetido = new RegExp(`^(?:[OA]s? )?${palavras.join("[^\\p{L}\\p{N}]+")}(?![\\p{L}\\p{N}])[)\\]”:,.–\\s-]*`, "iu");
  const objetivo = OBJETIVO.exec(resumo);
  const ateObjetivo = objetivo ? resumo.slice(0, objetivo.index + objetivo[0].length) : "";
  // frase que termina antes do objetivo já dizia alguma coisa: fica
  const antes = /[.!?]\s/.test(ateObjetivo) || !ateObjetivo ? (repetido.exec(resumo)?.[0] ?? "") : ateObjetivo;
  const texto = resumo.slice(antes.length);
  if (!antes || texto.length < 40) return { antes: "", texto: resumo };
  return { antes, texto: texto[0].toUpperCase() + texto.slice(1) };
}

// O que o navegador precisa para recalcular status, prazo, ordem e filtros.
export function itemLista(e: Edital): ItemLista {
  return {
    etapas: e.etapas,
    data_encerramento: e.data_encerramento,
    data_abertura: e.data_abertura,
    fluxo_continuo: e.fluxo_continuo,
    coletas_ausente: e.coletas_ausente,
    prazo_texto: e.prazo_texto,
    fonte: e.fonte_id,
    temas: e.temas,
    publico: e.publico_alvo,
    apoio: e.tipo_apoio,
    uf: e.abrangencia,
    novo: e.novo,
  };
}

// Abertos e encerrados dos últimos 60 dias, na ordem da lista.
export function listaPrincipal(editais: Edital[], hoje = hojeSaoPaulo()): Edital[] {
  return editais
    .filter(
      (e) =>
        emAberto(calcularStatus(e, hoje)) ||
        diasEntre(encerramento(e, hoje) ?? e.visto_pela_ultima_vez.slice(0, 10), hoje) <= JANELA_DIAS,
    )
    .sort((a, b) => comparar(a, b, hoje) || a.titulo.localeCompare(b.titulo, "pt-BR"));
}

export const abertosHoje = (editais: Edital[], hoje = hojeSaoPaulo()) =>
  listaPrincipal(editais, hoje).filter((e) => emAberto(calcularStatus(e, hoje)));

// Outros editais abertos do tema mais específico (o menos comum) deste; a mesma
// chamada publicada em outra fonte não conta como outro edital.
export function doMesmoTema(e: Edital, abertos: Edital[]) {
  const iguais = [e.id, ...e.tambem_divulgado_por.map((d) => d.edital_id)];
  const outros = abertos.filter((o) => !iguais.includes(o.id));
  return (
    e.temas
      .map((tema) => ({ tema, editais: outros.filter((o) => o.temas.includes(tema)) }))
      .filter((s) => s.editais.length)
      .sort((a, b) => a.editais.length - b.editais.length)
      .map((s) => ({ ...s, editais: s.editais.slice(0, 3) }))[0] ?? null
  );
}
