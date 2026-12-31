import { diaMes, diasEntre, encerramento, somarDias, type DadosStatus } from "./status.ts";

// Posição de cada edital no meio-disco do início. O CSS transforma `distancia`
// em raio e `angulo` em abertura (-1 é a esquerda, 1 é a direita).
const ALCANCE = 180; // dias na faixa de fora; o que passa disso fica na borda
const CENTRO = 0.2; // raio do miolo "hoje"

// Escala logarítmica: a diferença entre 1 e 7 dias importa mais que entre 100 e 107.
export const distancia = (dias: number) =>
  CENTRO + (1 - CENTRO) * Math.min(1, Math.log1p(dias) / Math.log1p(ALCANCE));

// Razão áurea: vizinhos na ordem do prazo caem longe um do outro, sem sorteio.
// O vão no meio é das legendas das faixas.
export function angulo(i: number): number {
  const t = (((i + 0.5) * 0.6180339887) % 1) * 2 - 1;
  return Math.sign(t) * (0.08 + 0.92 * Math.abs(t));
}

// Régua "Avançar no tempo": 26 semanas a partir de hoje.
export const SEMANAS = 26;

// Quantos prazos caem em cada semana; quem não tem dia marcado fica fora.
export function porSemana(itens: DadosStatus[], hoje: string): number[] {
  const semanas: number[] = Array(SEMANAS).fill(0);
  for (const item of itens) {
    const fim = encerramento(item, hoje);
    const semana = fim ? Math.floor(diasEntre(hoje, fim) / 7) : -1;
    if (semana in semanas) semanas[semana]++;
  }
  return semanas;
}

// [mês, dias até o dia 1 dele]; o que começa nos últimos 10 dias não cabe na ponta.
export function meses(hoje: string): [string, number][] {
  return Array.from({ length: SEMANAS * 7 - 10 }, (_, n) => [somarDias(hoje, n), n] as const)
    .filter(([dia]) => dia.endsWith("-01"))
    .map(([dia, n]) => [diaMes(dia)[1], n]);
}
