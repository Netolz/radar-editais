import assert from "node:assert/strict";
import { test } from "node:test";

import { gerarIcs } from "../src/lib/ics.ts";

const edital = {
  id: "cnpq-2026-27",
  titulo: "Chamada CNPq/MCTI nº 27/2026; ação, inovação e cooperação internacional em recursos hídricos",
  orgao: "CNPq",
  atualizado_em: "2026-12-09T20:58:10-03:00",
  etapas: [
    { nome: "Pré-proposta", data: "2026-12-31" },
    { nome: "Proposta completa", data: "2027-02-28" },
  ],
};
const ENDERECO = "https://exemplo.org/radar-editais/edital/cnpq-2026-27/";
const linhas = (hoje: string) => gerarIcs(edital, ENDERECO, hoje).replaceAll("\r\n ", "").split("\r\n");

test("um evento de dia inteiro por etapa que ainda não passou", () => {
  const todas = linhas("2026-12-31");
  assert.deepEqual(
    todas.filter((l) => l.startsWith("DT")),
    [
      "DTSTAMP:20261209T235810Z",
      "DTSTART;VALUE=DATE:20261231",
      "DTEND;VALUE=DATE:20270101",
      "DTSTAMP:20261209T235810Z",
      "DTSTART;VALUE=DATE:20270228",
      "DTEND;VALUE=DATE:20270301",
    ],
  );
  assert.equal(linhas("2027-01-01").filter((l) => l === "BEGIN:VEVENT").length, 1);
});

test("a mesma etapa mantém o UID, para a prorrogação atualizar o evento na agenda", () => {
  const uid = (hoje: string) => linhas(hoje).filter((l) => l.startsWith("UID:"));
  assert.equal(uid("2027-01-01")[0], uid("2026-12-31")[1]);
});

test("título com vírgula e ponto e vírgula sai escapado", () => {
  assert.ok(
    linhas("2027-01-01").includes(
      "SUMMARY:Prazo (proposta completa): Chamada CNPq/MCTI nº 27/2026\\; ação\\, inovação e cooperação internacional em recursos hídricos",
    ),
  );
});

test("nenhuma linha passa de 75 bytes, e toda quebra é CRLF", () => {
  const texto = gerarIcs(edital, ENDERECO, "2026-12-31");
  for (const l of texto.split("\r\n")) assert.ok(Buffer.byteLength(l) <= 75, l);
  assert.equal(texto.replaceAll("\r\n", "").includes("\n"), false);
  assert.ok(texto.startsWith("BEGIN:VCALENDAR\r\n") && texto.endsWith("END:VCALENDAR\r\n"));
});
