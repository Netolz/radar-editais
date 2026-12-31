// O que a lista e o meio-disco mostram do prazo: dia, quanto falta, grupo e posição.
import assert from "node:assert/strict";
import { test } from "node:test";

import { aberturas, distancia } from "../src/lib/radar.ts";
import { blocoData, grupoPrazo, textoFalta, type DadosStatus } from "../src/lib/status.ts";

const hoje = "2026-12-30";
const base: DadosStatus = {
  etapas: [], data_encerramento: null, data_abertura: null, fluxo_continuo: false, coletas_ausente: 0, prazo_texto: null,
};
const com = (d: Partial<DadosStatus>) => ({ ...base, ...d });

test("quanto falta conta o último dia e fica calado sem data", () => {
  const falta = (d: Partial<DadosStatus>) => textoFalta(com(d), hoje);
  assert.equal(falta({ data_encerramento: "2026-12-30" }), "último dia");
  assert.equal(falta({ data_encerramento: "2026-12-31" }), "falta 1 dia");
  assert.equal(falta({ data_encerramento: "2027-01-14" }), "faltam 15 dias");
  assert.equal(falta({ data_encerramento: "2026-12-29" }), "");
  assert.equal(falta({}), "");
  assert.equal(falta({ data_encerramento: "2027-03-01", data_abertura: "2027-01-05" }), "abre em 05/01/2027");
  assert.equal(falta({ data_encerramento: "2027-03-01", coletas_ausente: 4 }), "");
});

test("bloco da data mostra dia e mês, ou diz por que não há dia", () => {
  assert.deepEqual(blocoData(com({ data_encerramento: "2027-02-03" }), hoje), ["3", "fev"]);
  assert.deepEqual(blocoData(com({ etapas: [{ nome: "Pré-proposta", data: "2026-12-01" }, { nome: "Proposta", data: "2027-05-31" }] }), hoje), ["31", "mai"]);
  assert.deepEqual(blocoData(com({ fluxo_continuo: true }), hoje), ["", "fluxo contínuo"]);
  assert.deepEqual(blocoData(base, hoje), ["", "sem dia marcado"]);
});

test("grupo da lista segue a mesma ordem de comparar()", () => {
  const grupo = (d: Partial<DadosStatus>) => grupoPrazo(com(d), hoje);
  assert.equal(grupo({ data_encerramento: "2026-12-31" }), "Dezembro de 2026");
  assert.equal(grupo({ data_encerramento: "2027-03-01" }), "Março de 2027");
  assert.equal(grupo({}), "Sem dia marcado");
  assert.equal(grupo({ fluxo_continuo: true, data_encerramento: "2027-03-01" }), "Fluxo contínuo");
  assert.equal(grupo({ data_encerramento: "2026-12-01" }), "Encerrados");
  assert.equal(grupo({ coletas_ausente: 4 }), "Encerrados");
});

test("no meio-disco, prazo mais curto fica mais perto do centro", () => {
  const d = [0, 1, 7, 30, 90, 180].map(distancia);
  assert.deepEqual(d, [...d].sort((a, b) => a - b));
  assert.equal(new Set(d).size, d.length);
  assert.ok(d[0] > 0 && d[5] === 1);
  assert.equal(distancia(4000), 1);
});

test("pontos cabem no meio-disco, longe do eixo das legendas e sem empilhar", () => {
  const t = aberturas(Array.from({ length: 60 }, (_, i) => String(i))); // 60 prazos diferentes
  assert.ok(t.every((v) => Math.abs(v) >= 0.08 && Math.abs(v) <= 1));
  const ordem = t.slice(0, 24).sort((a, b) => a - b);
  assert.ok(ordem.every((v, i) => !i || v - ordem[i - 1] > 0.03));
});
