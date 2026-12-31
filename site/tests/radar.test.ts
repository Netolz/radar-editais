// A linha do tempo do início: prazos por semana, meses na régua e dias à frente.
import assert from "node:assert/strict";
import { test } from "node:test";

import { meses, porSemana, SEMANAS } from "../src/lib/radar.ts";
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

test("a régua marca o dia 1 de cada mês e não deixa nome cortado na ponta", () => {
  assert.deepEqual(meses(hoje), [["jan", 2], ["fev", 33], ["mar", 61], ["abr", 92], ["mai", 122], ["jun", 153]]);
  assert.deepEqual(meses("2027-01-01")[0], ["jan", 0]);
});
