import assert from "node:assert/strict";
import { test } from "node:test";

import { areaPorExtenso, combina, nomeEstado, nomePublico, palavrasBusca, raiz, trechosAchados, type ItemLista } from "../src/lib/filtros.ts";

const HOJE = "2026-12-30";
const item: ItemLista = {
  etapas: [{ nome: "Inscrições", data: "2027-01-06" }],
  data_encerramento: "2027-01-06",
  data_abertura: null,
  fluxo_continuo: false,
  coletas_ausente: 0,
  prazo_texto: null,
  fonte: "finep",
  temas: ["cti", "saude"],
  publico: ["MPE/startup", "município"],
  apoio: ["não reembolsável"],
  uf: ["SP", "MG"],
  novo: "2026-12-25",
};
const passa = (busca: string, hoje = HOJE, i = item) => combina(i, new URLSearchParams(busca), hoje);

test("cada filtro aceita o que o edital tem e recusa o que não tem", () => {
  for (const [sim, nao] of [
    ["fonte=finep", "fonte=cnpq"],
    ["tema=saude", "tema=agro"],
    ["publico=MPE%2Fstartup", "publico=OSC"],
    ["publico=munic%C3%ADpio", "publico=estado"],
    ["apoio=n%C3%A3o+reembols%C3%A1vel", "apoio=bolsa"],
    ["uf=MG", "uf=nacional"],
    ["status=encerrando", "status=aberto"],
    ["prazo=7", "prazo=6"],
  ]) {
    assert.equal(passa(sim), true, sim);
    assert.equal(passa(nao), false, nao);
  }
});

test("filtros somam: todos precisam valer", () => {
  assert.equal(passa("fonte=finep&tema=cti&uf=SP"), true);
  assert.equal(passa("fonte=finep&tema=agro&uf=SP"), false);
});

test("sem filtro de status, encerrado fica de fora; com todos, aparece", () => {
  assert.equal(passa("", "2027-01-06"), true);
  assert.equal(passa("", "2027-01-07"), false);
  assert.equal(passa("status=todos", "2027-01-07"), true);
  assert.equal(passa("status=encerrado", "2027-01-07"), true);
  assert.equal(passa("prazo=30&status=todos", "2027-01-07"), false); // o prazo já passou
});

test("novos: até 7 dias desde que apareceu", () => {
  const longe = { ...item, etapas: [], data_encerramento: null };
  assert.equal(passa("novos=1", "2027-01-01", longe), true);
  assert.equal(passa("novos=1", "2027-01-02", longe), false);
  assert.equal(passa("novos=1", HOJE, { ...longe, novo: null }), false);
});

test("fluxo contínuo sem data não entra na faixa de prazo", () => {
  const fluxo = { ...item, etapas: [], data_encerramento: null, fluxo_continuo: true };
  assert.equal(passa("prazo=60", HOJE, fluxo), false);
  assert.equal(passa("", HOJE, fluxo), true);
});

test("busca ignora acento e palavras que todo edital tem", () => {
  assert.equal(palavrasBusca("Editais de Saúde"), "saude");
  assert.equal(palavrasBusca("chamada CNPq 27/2026"), "cnpq 27/2026");
  assert.equal(palavrasBusca("CNPq n° 27/2026"), "cnpq 27/2026"); // nº, n°, n.º e n. são o mesmo sinal
  assert.equal(palavrasBusca("CNPq N.º 27/2026"), "cnpq 27/2026");
  assert.equal(palavrasBusca("  edital  "), ""); // só palavra genérica: não filtra nada
});

test("singular e plural são a mesma palavra para a busca", () => {
  for (const [um, varios] of [
    ["bolsa", "Bolsas"],
    ["empresa", "empresas"],
    ["mulher", "mulheres"],
    ["pesquisador", "pesquisadores"],
    ["inovação", "inovações"],
    ["ambiental", "ambientais"],
    ["sustentável", "sustentáveis"],
    ["jovem", "jovens"],
    ["ONG", "ONGs"],
    ["análise", "análises"],
  ]) {
    assert.equal(raiz(varios), raiz(um), varios);
  }
  for (const sigla of ["SUS", "RS", "ES", "MS"]) assert.equal(raiz(sigla), sigla.toLowerCase());
});

test("sigla que só quem é da área conhece ganha nome de gente", () => {
  assert.equal(nomePublico("OSC"), "ONG ou OSC");
  assert.equal(nomePublico("ICT"), "universidade ou ICT");
  assert.equal(nomePublico("pesquisador"), "pesquisador");
  assert.equal(nomeEstado("SP"), "São Paulo");
  assert.equal(nomeEstado("nacional"), "Nacional");
  assert.equal(areaPorExtenso("socioambiental"), "socioambiental meio ambiente");
  assert.equal(areaPorExtenso("cti"), "cti");
});

test("a palavra buscada é achada no texto, com acento, começo de palavra e sigla inteira", () => {
  const achar = (texto: string, busca: string) => trechosAchados(texto, busca).map(([de, ate]) => texto.slice(de, ate));
  assert.deepEqual(achar("Saúde e inovação em saúde", "saude"), ["Saúde", "saúde"]);
  assert.deepEqual(achar("Bolsas de Inovação Tecnológica", "inova"), ["Inova"]); // só o que foi escrito
  assert.deepEqual(achar("SUS e desenvolvimento sustentável", "sus"), ["SUS"]); // a mesma regra da busca
  assert.deepEqual(achar("Chamada CNPq nº 27/2026", "chamada cnpq 27/2026"), ["CNPq", "27", "2026"]);
  assert.deepEqual(achar("Bolsa de pós-doutorado e inovação", "bolsas inovações"), ["Bolsa", "inovação"]);
  assert.deepEqual(achar("Bolsas de mestrado", "bolsa"), ["Bolsas"]);
  assert.deepEqual(achar("Edital de apoio", "edital de"), []);
  assert.deepEqual(achar("Edital de apoio", ""), []);
});
