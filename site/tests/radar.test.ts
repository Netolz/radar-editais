// A linha do tempo do início: prazos por semana, meses na régua e dias à frente.
import assert from "node:assert/strict";
import { test } from "node:test";

import { aberturas, distancia, meses, porSemana, raios, SEMANAS, tira } from "../src/lib/radar.ts";
import { somarDias, type DadosStatus } from "../src/lib/status.ts";

const hoje = "2026-12-30";
const com = (d: Partial<DadosStatus>): DadosStatus => ({
  etapas: [], data_encerramento: null, data_abertura: null, fluxo_continuo: false, coletas_ausente: 0, prazo_texto: null, ...d,
});
const prazo = (data_encerramento: string) => com({ data_encerramento });

test("somar dias vira o mês e o ano", () => {
  assert.equal(somarDias(hoje, 0), "2026-12-30");
  assert.equal(somarDias(hoje, 2), "2027-01-01");
  assert.equal(somarDias(hoje, 61), "2027-03-01");
});

test("cada prazo cai na sua semana; o sétimo dia já é a segunda", () => {
  const semanas = porSemana([prazo("2026-12-30"), prazo("2027-01-05"), prazo("2027-01-06")], hoje);
  assert.equal(semanas.length, SEMANAS);
  assert.deepEqual(semanas.slice(0, 3), [2, 1, 0]);
});

test("sem data, vencido ou além da régua fica fora; com etapas, vale a próxima", () => {
  const fora = [com({}), prazo("2026-12-29"), prazo(somarDias(hoje, SEMANAS * 7))];
  assert.equal(porSemana(fora, hoje).reduce((a, b) => a + b), 0);
  const etapas = [{ nome: "Pré-proposta", data: "2026-12-01" }, { nome: "Proposta", data: "2027-01-14" }];
  assert.equal(porSemana([com({ etapas })], hoje)[2], 1);
});

test("a régua começa pelo mês de hoje quando há lugar até o próximo", () => {
  assert.deepEqual(meses("2027-01-04").slice(0, 2), [["jan", 0], ["fev", 28]]);
  assert.deepEqual(meses("2027-01-11").slice(0, 2), [["jan", 0], ["fev", 21]]);
  assert.deepEqual(meses("2027-01-12")[0], ["fev", 20]); // os dois nomes encostariam
});

test("a régua marca o dia 1 de cada mês e não deixa nome cortado na ponta", () => {
  assert.deepEqual(meses(hoje), [["jan", 2], ["fev", 33], ["mar", 61], ["abr", 92], ["mai", 122], ["jun", 153]]);
  assert.deepEqual(meses("2027-01-01")[0], ["jan", 0]);
});

// A mesma conta do CSS, no celular mais estreito (320 px): raio de 269 px, ponto de 9 px.
function menorVao(dias: number[]): number {
  const t = aberturas(dias.map((d) => somarDias(hoje, d)));
  const pontos = raios(dias).map((f, i) => {
    const a = t[i] * 0.94 * Math.asin(Math.min(1, 0.52 / f));
    return [Math.sin(a) * f * 269 + Math.sign(t[i]) * f * 25, Math.cos(a) * f * 269];
  });
  const vaos = pontos.flatMap(([x, y], i) => pontos.slice(0, i).map((p) => Math.hypot(p[0] - x, p[1] - y)));
  return Math.min(...vaos) - 9;
}

test("muitos prazos no mesmo dia se abrem em fileiras: nenhum ponto encosta no outro", () => {
  const nesseDia = (n: number, dia: number) => Array<number>(n).fill(dia);
  for (const n of [2, 5, 6, 8, 11, 12, 22, 23]) {
    assert.ok(menorVao([...nesseDia(n, 0), 1, 6, 11, 11]) > 2, `${n} hoje: ${menorVao(nesseDia(n, 0))}`);
    assert.ok(menorVao(nesseDia(n, 1)) > 2, `${n} amanhã: ${menorVao(nesseDia(n, 1))}`);
  }
});

test("a fileira fica entre o dia dela e o seguinte, e quem está só fica na distância exata", () => {
  const r = raios([...Array<number>(22).fill(0), 1, 7]);
  assert.ok(r.slice(0, 22).every((f) => f >= distancia(0) && f < distancia(1)));
  assert.deepEqual(r.slice(22), [distancia(1), distancia(7)]);
  assert.ok(aberturas(Array<string>(23).fill(hoje)).every((t) => t !== 0 && Math.abs(t) < 1)); // 0 quebra a conta do CSS
});

test("na tira, cada prazo fica no seu dia, e vizinhos sobem de fileira em vez de se cobrir", () => {
  assert.deepEqual(tira([0, 91, 182]), [{ x: 0, fila: 0 }, { x: 0.5, fila: 0 }, { x: 1, fila: 0 }]);
  assert.deepEqual(tira([30, 30, 30]).map((p) => p.fila), [0, 1, 2]);
  assert.deepEqual(tira([30, 31, 60]).map((p) => p.fila), [0, 1, 0]);
  // na tira mais estreita (225 px, celular de 320), um ponto de 9 px cabe no vão
  const perto = tira([0, 6, 7, 14]);
  const fila0 = perto.filter((p) => p.fila === 0).map((p) => p.x * 225);
  assert.ok(fila0.slice(1).every((x, i) => x - fila0[i] >= 9), String(fila0));
  assert.deepEqual(tira([]), []);
});
