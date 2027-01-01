import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";

import { abertosHoje, doMesmoTema, lerArquivo, listaPrincipal, trecho, type Edital } from "../src/lib/editais.ts";

const edital = (id: string, coletado: string, prazo: string | null) => ({
  id,
  fonte_id: id.split("-")[0],
  titulo: id,
  etapas: prazo ? [{ nome: "Inscrições", data: prazo }] : [],
  data_encerramento: prazo,
  data_abertura: null,
  fluxo_continuo: false,
  coletas_ausente: 0,
  prazo_texto: null,
  coletado_em: `${coletado}T07:17:00-03:00`,
  visto_pela_ultima_vez: "2026-12-30T07:17:00-03:00",
});

function ler(editais: object[]) {
  process.env.RADAR_DADOS = mkdtempSync(join(tmpdir(), "radar-"));
  writeFileSync(join(process.env.RADAR_DADOS, "editais.json"), JSON.stringify({ editais }));
  return lerArquivo().editais;
}
const ids = (lista: Edital[]) => lista.map((e) => e.id);

test("na primeira coleta de uma fonte nada é novo; depois, só o que entrou", () => {
  const editais = ler([
    edital("cnpq-1", "2026-12-09", null),
    edital("cnpq-2", "2026-12-30", null),
    edital("capes-1", "2026-12-30", null), // fonte ligada agora
    edital("capes-2", "2026-12-30", null),
  ]);
  assert.deepEqual(editais.map((e) => e.novo), [null, "2026-12-30", null, null]);
});

test("a lista guarda os encerrados por 60 dias; os mais antigos ficam só na página própria", () => {
  const editais = ler([
    edital("a-60dias", "2026-12-09", "2026-10-31"),
    edital("a-61dias", "2026-12-09", "2026-10-30"),
    edital("a-aberto", "2026-12-09", "2027-02-01"),
  ]);
  assert.deepEqual(ids(listaPrincipal(editais, "2026-12-30")), ["a-aberto", "a-60dias"]);
  assert.equal(editais.length, 3);
});

test("sugere editais abertos do tema mais específico, sem repetir a mesma chamada", () => {
  const com = (id: string, prazo: string, temas: string[], mais = {}) => ({
    ...edital(id, "2026-12-09", prazo),
    temas,
    tambem_divulgado_por: [],
    ...mais,
  });
  const editais = ler([
    com("a-este", "2027-02-01", ["cti", "saude"], { tambem_divulgado_por: [{ edital_id: "b-copia" }] }),
    com("b-copia", "2027-02-01", ["cti", "saude"]),
    com("a-saude", "2027-03-01", ["saude"]),
    com("a-saude-velho", "2026-12-20", ["saude"]),
    com("a-cti1", "2027-01-20", ["cti"]),
    com("a-cti2", "2027-01-10", ["cti"]),
    com("a-so", "2027-01-10", ["clima"]),
  ]);
  const abertos = abertosHoje(editais, "2026-12-30");
  const sugestao = (id: string) => {
    const s = doMesmoTema(editais.find((e) => e.id === id)!, abertos);
    return s && [s.tema, ids(s.editais)];
  };
  assert.deepEqual(sugestao("a-este"), ["saude", ["a-saude"]]);
  assert.deepEqual(sugestao("a-cti1"), ["cti", ["a-cti2", "a-este", "b-copia"]]);
  assert.equal(sugestao("a-so"), null); // nenhum outro edital de clima
});

test("título e resumo saem com travessão, ordinal e aspas certos, sem soltar o número do nº", () => {
  const [e] = ler([
    {
      ...edital("cnpq-1", "2026-12-09", null),
      titulo: 'Chamada CNPq N° 40/2026 - Projeto "Mar" do Norte-Sul',
      resumo: "Auxílio cienơfico - Regular, edital n.º 3.",
    },
  ]);
  assert.equal(e.titulo, "Chamada CNPq Nº\u00a040/2026\u00a0– Projeto “Mar” do Norte-Sul");
  assert.equal(e.resumo, "Auxílio científico\u00a0– Regular, edital nº\u00a03.");
});

test("o trecho da lista começa pelo que o edital faz, não pelo título de novo", () => {
  const casos = [
    [
      "Chamada CNPq nº 33/2026 – Bolsas de Produtividade",
      "O CNPq torna pública a Chamada CNPq nº 33/2026, que tem por objeto conceder bolsas nas seguintes modalidades: Produtividade em Pesquisa.",
      "Conceder bolsas nas seguintes modalidades: Produtividade em Pesquisa.",
    ],
    [
      "Pesquisa Clínica para o SUS",
      "SELEÇÃO PÚBLICA MCTI/FINEP/FNDCT – Pesquisa Clínica para o SUS Esta Seleção Pública objetiva conceder recursos não reembolsáveis para apoiar projetos.",
      "Conceder recursos não reembolsáveis para apoiar projetos.",
    ],
    [
      "Programa de Apoio Indígena (PDAI)",
      "O Programa de Apoio Indígena (PDAI) é uma iniciativa da CAPES destinada a ampliar o acesso à pós-graduação.",
      "É uma iniciativa da CAPES destinada a ampliar o acesso à pós-graduação.",
    ],
  ];
  for (const [titulo, resumo, esperado] of casos) {
    const { antes, texto } = trecho(titulo, resumo);
    assert.equal(texto, esperado);
    // o que saiu da vista continua valendo para a busca
    assert.equal((antes + texto).toLowerCase(), resumo.toLowerCase());
  }
});

test("resumo que não repete o título fica inteiro", () => {
  for (const resumo of [
    "Área: inovação. Modalidade: PIPE – Fase 1.",
    "A Portaria nº 120 criou o programa. Ele tem por objetivo formar professores da rede pública de ensino.", // a 1ª frase conta algo
    "Prêmio CAPES de Tese 2026.", // não sobraria nada
  ]) {
    assert.deepEqual(trecho("Prêmio CAPES de Tese", resumo), { antes: "", texto: resumo });
  }
});
