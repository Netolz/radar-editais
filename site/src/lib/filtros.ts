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
  const buscadas = palavrasBusca(busca).match(PALAVRA) ?? [];
  return [...texto.matchAll(PALAVRA)].flatMap(({ 0: palavra, index }): [number, number][] => {
    const aqui = normalizar(palavra);
    const achou = buscadas.find((b) => aqui === b || (b.length > 3 && aqui.startsWith(b)));
    return achou ? [[index, index + achou.length]] : [];
  });
}
