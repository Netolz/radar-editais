// Filtros da lista, os mesmos parâmetros que ficam na URL (/editais/?tema=agro&uf=SP).
import { calcularStatus, diasEntre, emAberto, encerramento, type DadosStatus } from "./status.ts";

export const DIAS_NOVO = 7;

export interface ItemLista extends DadosStatus {
  fonte: string;
  temas: string[];
  publico: string[];
  apoio: string[];
  uf: string[];
  novo: string | null; // dia em que apareceu; null = veio na primeira coleta da fonte
}

export function combina(item: ItemLista, filtros: URLSearchParams, hoje: string): boolean {
  const quer = (nome: string) => filtros.get(nome) || null;
  const contem = (nome: string, valores: string[]) => !quer(nome) || valores.includes(quer(nome)!);

  const status = calcularStatus(item, hoje);
  const querStatus = quer("status");
  if (querStatus ? querStatus !== "todos" && querStatus !== status : !emAberto(status)) return false;

  if (quer("prazo")) {
    const fim = encerramento(item, hoje);
    if (!fim || fim < hoje || diasEntre(hoje, fim) > Number(quer("prazo"))) return false;
  }
  if (quer("novos") && !(item.novo && diasEntre(item.novo, hoje) <= DIAS_NOVO)) return false;

  return (
    contem("fonte", [item.fonte]) &&
    contem("tema", item.temas) &&
    contem("publico", item.publico) &&
    contem("apoio", item.apoio) &&
    contem("uf", item.uf)
  );
}

export const normalizar = (texto: string) => texto.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();

// A mesma palavra no singular e no plural vira uma só: "bolsas" acha "bolsa", e "inovação",
// "inovações". Não é dicionário: basta que os dois lados da busca passem por aqui.
export function raiz(palavra: string): string {
  const p = normalizar(palavra);
  if (p.length < 4) return p; // SUS, RS, MS
  return p
    .replace(/(?<=..)[oa]es$/, "ao")
    .replace(/(?<=..)([ae])is$/, (_, v) => `${v}l`)
    .replace(/(?<=..)ns$/, "m")
    .replace(/(?<=..)([rz])es$/, "$1")
    .replace(/(?<=..)s$/, "");
}

// O dado guarda a sigla; a tela e a busca usam também o nome que todo mundo conhece.
const PUBLICOS: Record<string, string> = {
  ICT: "universidade ou ICT",
  OSC: "ONG ou OSC",
  "MPE/startup": "startup ou pequena empresa",
};
export const nomePublico = (publico: string) => PUBLICOS[publico] ?? publico;

// prettier-ignore
const ESTADOS: Record<string, string> = {
  AC: "Acre", AL: "Alagoas", AM: "Amazonas", AP: "Amapá", BA: "Bahia", CE: "Ceará", DF: "Distrito Federal",
  ES: "Espírito Santo", GO: "Goiás", MA: "Maranhão", MG: "Minas Gerais", MS: "Mato Grosso do Sul", MT: "Mato Grosso",
  PA: "Pará", PB: "Paraíba", PE: "Pernambuco", PI: "Piauí", PR: "Paraná", RJ: "Rio de Janeiro",
  RN: "Rio Grande do Norte", RO: "Rondônia", RR: "Roraima", RS: "Rio Grande do Sul", SC: "Santa Catarina",
  SE: "Sergipe", SP: "São Paulo", TO: "Tocantins", nacional: "Nacional",
};
export const nomeEstado = (uf: string) => ESTADOS[uf] ?? uf;

// Outro nome da mesma área, só para a busca: quem escreve "meio ambiente" quer a área toda.
const AREAS: Record<string, string> = {
  agro: "agricultura agropecuária",
  clima: "mudanças climáticas",
  cultura: "arte",
  saude: "medicina",
  seguranca: "defesa",
  socioambiental: "meio ambiente",
};
export const areaPorExtenso = (tema: string) => [tema, AREAS[tema]].filter(Boolean).join(" ");

const GENERICAS = /^(n[.º°]*|edita(l|is)|chamadas?|public[ao]s?|a|o|as|os|e|em|de|d[aeo]s?|n[ao]s?|para|com|por)$/;

// Tira da busca o que não distingue um edital do outro ("editais de saúde" -> "saude").
export function palavrasBusca(q: string): string {
  return normalizar(q)
    .split(/\s+/)
    .filter((p) => p && !GENERICAS.test(p))
    .join(" ");
}

// Onde a busca aparece no texto, para realçar: palavra inteira, ou começo dela a partir
// de quatro letras, como na busca. Palavra achada com erro de digitação fica sem realce.
export function trechosAchados(texto: string, busca: string): [number, number][] {
  const PALAVRA = /[\p{L}\p{N}]+/gu;
  const buscadas = (palavrasBusca(busca).match(PALAVRA) ?? []).map(raiz);
  return [...texto.matchAll(PALAVRA)].flatMap(({ 0: palavra, index }): [number, number][] => {
    if (buscadas.includes(raiz(palavra))) return [[index, index + palavra.length]];
    const comeco = buscadas.find((b) => b.length > 3 && normalizar(palavra).startsWith(b));
    return comeco ? [[index, index + comeco.length]] : [];
  });
}
