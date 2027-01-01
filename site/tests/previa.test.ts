import assert from "node:assert/strict";
import { test } from "node:test";

import sharp from "sharp";

import { previa, texto, tituloDaPrevia } from "../src/lib/previa.ts";

const edital = {
  id: "x", titulo: "Chamada CNPq nº 33/2026", orgao: "CNPq", data_abertura: null, data_encerramento: "2027-02-15",
  etapas: [{ nome: "Inscrições", data: "2027-02-15" }], fluxo_continuo: false, prazo_texto: null,
} as any;

test("a letra da prévia é a do site, e não uma trocada pelo sistema", async () => {
  const largura = async (fonte: "larga" | "texto") => (await texto("15 fev Ação nº", fonte, 100)).info.width;
  assert.ok(Math.abs((await largura("larga")) - 777) <= 3, String(await largura("larga")));
  assert.ok(Math.abs((await largura("texto")) - 631) <= 3, String(await largura("texto")));
});

test("a prévia tem o tamanho pedido pelas redes e cabe numa mensagem", async () => {
  const jpg = await previa(edital, "2027-01-01");
  const { width, height, format } = await sharp(jpg).metadata();
  assert.deepEqual([width, height, format], [1200, 630, "jpeg"]);
  assert.ok(jpg.length < 150_000, String(jpg.length));
});

test("o título cabe em três linhas, mesmo em maiúsculas, e nunca chega na data", async () => {
  const curto = await tituloDaPrevia("DFG");
  assert.deepEqual([curto.linhas, curto.px], [1, 54]);
  const caixaAlta = await tituloDaPrevia(
    "CHAMADA CNPq Nº 38/2026 – CIÊNCIA, TECNOLOGIA E INOVAÇÃO PARA ENFRENTAMENTO AO FEMINICÍDIO E ÀS VIOLÊNCIAS DE GÊNERO",
  );
  assert.ok(caixaAlta.linhas <= 3 && caixaAlta.altura <= 165, JSON.stringify([caixaAlta.linhas, caixaAlta.altura]));
});

test("título esquisito não derruba a publicação do site", async () => {
  await previa({ ...edital, titulo: "EDITAL_DE_CHAMAMENTO_PUBLICO_FOMENTO_INOVACAO_SUSTENTABILIDADE_2026" }, "2027-01-01");
  await previa({ ...edital, titulo: "Chamada\u000b 12/2026 \u0001" }, "2027-01-01");
});

test("título com & e < não quebra a prévia, e o comprido termina em reticências", async () => {
  await previa({ ...edital, titulo: "P&D <b> em Saúde & Bem-estar" }, "2027-01-01");
  const a = await previa({ ...edital, titulo: "Programa de Cooperação ".repeat(12) }, "2027-01-01");
  const b = await previa({ ...edital, titulo: "Programa de Cooperação ".repeat(30) }, "2027-01-01");
  assert.ok(a.equals(b)); // o corte é o mesmo: nada depois dele muda a imagem
});
