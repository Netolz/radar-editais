import { diaMes, diasEntre, encerramento, somarDias, type DadosStatus } from "./status.ts";

// Posição de cada edital no meio-disco do início. O CSS transforma `distancia`
// em raio e `abertura` em ângulo (-1 é a esquerda, 1 é a direita).
const ALCANCE = 180; // dias na faixa de fora; o que passa disso fica na borda
const CENTRO = 0.2; // raio do miolo "hoje"

// Escala logarítmica: a diferença entre 1 e 7 dias importa mais que entre 100 e 107.
export const distancia = (dias: number) =>
  CENTRO + (1 - CENTRO) * Math.min(1, Math.log1p(dias) / Math.log1p(ALCANCE));

// Prazos do mesmo dia caem no mesmo arco. Até SOLTOS, espalham-se à vontade; acima
// disso vão em passos iguais, com até FILEIRA lado a lado (o que cabe no arco menor).
// shortcut: acima de uns 30 no mesmo dia voltam a encostar no celular; aí, diminuir o ponto.
const SOLTOS = 5;
const FILEIRA = 11;

function quantos<T extends string | number>(lista: T[]): Map<T, number> {
  const total = new Map<T, number>();
  for (const x of lista) total.set(x, (total.get(x) ?? 0) + 1);
  return total;
}

// Razão áurea: vizinhos na ordem do prazo caem longe um do outro, sem sorteio.
const aurea = (i: number) => ((i + 0.5) * 0.6180339887) % 1;

// Dia cheio anda no sentido do relógio; o primeiro fica a uns 45°, com o ponteiro de pé.
const casa = (i: number, n: number) => (i + Math.round(n / 4)) % n;

// Abertura de cada ponto, na ordem do prazo.
export function aberturas(prazos: string[]): number[] {
  const total = quantos(prazos);
  return prazos.map((prazo, i) => {
    const n = total.get(prazo)!;
    const primeiro = prazos.indexOf(prazo);
    const t = (n > SOLTOS ? (casa(i - primeiro, n) + aurea(primeiro)) / n : aurea(i)) * 2 - 1;
    return (t < 0 ? -1 : 1) * (0.08 + 0.92 * Math.abs(t)); // o vão no meio é das legendas
  });
}

// Raio de cada ponto. Dia cheio se abre em fileiras alternadas, sem chegar ao dia seguinte.
export function raios(dias: number[]): number[] {
  const total = quantos(dias);
  const vez = new Map<number, number>();
  return dias.map((d) => {
    const i = vez.get(d) ?? 0;
    vez.set(d, i + 1);
    const n = total.get(d)!;
    const filas = Math.ceil(n / FILEIRA);
    return distancia(d) + ((distancia(d + 1) - distancia(d)) * (casa(i, n) % filas)) / filas;
  });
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

// [mês, dias até o dia 1 dele]; o que começa nos últimos 10 dias não cabe na ponta. O mês
// de hoje abre a régua se faltarem 3 semanas para o próximo; menos que isso, encostariam.
export function meses(hoje: string): [string, number][] {
  const primeiros = Array.from({ length: SEMANAS * 7 - 10 }, (_, n) => [somarDias(hoje, n), n] as const).filter(
    ([dia]) => dia.endsWith("-01"),
  );
  if (primeiros[0][1] >= 21) primeiros.unshift([hoje, 0]);
  return primeiros.map(([dia, n]) => [diaMes(dia)[1], n]);
}

// Tira de prazos da página Fontes, com a mesma régua: posição de 0 a 1 e fileira de cada
// ponto, na ordem do prazo. Quem ficaria a menos de VAO do vizinho sobe uma fileira.
const VAO = 0.04; // um ponto, na tira do celular
export function tira(dias: number[]): { x: number; fila: number }[] {
  const ultimo: number[] = []; // até onde cada fileira já está ocupada
  return dias.map((d) => {
    const x = d / (SEMANAS * 7);
    let fila = ultimo.findIndex((u) => x - u >= VAO);
    if (fila < 0) fila = ultimo.length;
    ultimo[fila] = x;
    return { x, fila };
  });
}
