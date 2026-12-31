import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";

import { abertosHoje, doMesmoTema, lerArquivo, listaPrincipal, type Edital } from "../src/lib/editais.ts";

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
