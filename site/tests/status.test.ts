import assert from "node:assert/strict";
import { test } from "node:test";

import { calcularStatus, comparar, encerramento, repetidas, textoPrazo, type DadosStatus } from "../src/lib/status.ts";

const dados = (d: Partial<DadosStatus>): DadosStatus => ({
  etapas: [],
  data_encerramento: null,
  data_abertura: null,
  fluxo_continuo: false,
  coletas_ausente: 0,
  prazo_texto: null,
  ...d,
});
const umaEtapa = (data: string) => dados({ etapas: [{ nome: "Inscrições", data }], data_encerramento: data });
const duasEtapas = dados({
  etapas: [
    { nome: "Pré-proposta", data: "2027-01-10" },
    { nome: "Proposta completa", data: "2027-03-20" },
  ],
  data_encerramento: "2027-01-10",
});

test("o dia do prazo ainda vale; no dia seguinte está encerrado", () => {
  const e = umaEtapa("2026-12-31");
  assert.equal(calcularStatus(e, "2026-12-31"), "encerrando");
  assert.equal(calcularStatus(e, "2027-01-01"), "encerrado");
});

test("depois da primeira etapa, vale a seguinte, mesmo com o dado gravado antes", () => {
  assert.equal(encerramento(duasEtapas, "2027-01-10"), "2027-01-10");
  assert.equal(encerramento(duasEtapas, "2027-01-11"), "2027-03-20");
  assert.equal(calcularStatus(duasEtapas, "2027-01-11"), "aberto");
  assert.equal(textoPrazo(duasEtapas, "2027-01-10"), "Prazo: 10/01/2027 (pré-proposta)");
  assert.equal(textoPrazo(duasEtapas, "2027-01-11"), "Prazo: 20/03/2027 (proposta completa)");
});

test("texto do prazo nunca inventa dia nem diz o status", () => {
  assert.equal(textoPrazo(umaEtapa("2026-12-31"), "2027-02-01"), "Prazo: 31/12/2026");
  assert.equal(textoPrazo(dados({ fluxo_continuo: true }), "2027-01-01"), "Fluxo contínuo");
  assert.equal(
    textoPrazo(dados({ prazo_texto: "Data-limite: fim de março de 2027" }), "2027-01-01"),
    "Prazo: fim de março de 2027 (sem dia exato)",
  );
  assert.equal(textoPrazo(dados({}), "2027-01-01"), "Prazo não informado pela fonte");
});

test("ordem: prazo mais próximo, sem prazo, fluxo contínuo e, por fim, encerrados", () => {
  const itens = {
    encerradoAntigo: umaEtapa("2026-11-01"),
    encerradoRecente: umaEtapa("2026-12-30"),
    fluxo: dados({ fluxo_continuo: true }),
    semPrazo: dados({}),
    marco: umaEtapa("2027-03-01"),
    etapas: duasEtapas,
    fevereiro: umaEtapa("2027-02-01"),
  };
  const ordem = (hoje: string) =>
    Object.entries(itens)
      .sort(([, a], [, b]) => comparar(a, b, hoje))
      .map(([nome]) => nome);
  const fim = ["semPrazo", "fluxo", "encerradoRecente", "encerradoAntigo"];
  assert.deepEqual(ordem("2026-12-31"), ["etapas", "fevereiro", "marco", ...fim]);
  // passada a pré-proposta (10/01), a chamada vai para o lugar da proposta completa (20/03)
  assert.deepEqual(ordem("2027-01-11"), ["fevereiro", "marco", "etapas", ...fim]);
});

test("o dia aparece só no primeiro edital de cada data, e de novo quando o trecho da lista muda", () => {
  const continuo = dados({ fluxo_continuo: true });
  const lista = [
    umaEtapa("2026-12-31"),
    umaEtapa("2026-12-31"),
    umaEtapa("2027-12-31"), // mesmo dia e mês, outro ano
    dados({}),
    dados({}),
    continuo,
    continuo,
    umaEtapa("2026-12-20"), // encerrado
  ];
  assert.deepEqual(repetidas(lista, "2026-12-30"), [false, true, false, false, true, false, true, false]);
  assert.deepEqual(repetidas([], "2026-12-30"), []);
});
