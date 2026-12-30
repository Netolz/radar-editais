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
