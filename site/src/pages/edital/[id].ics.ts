// Arquivo de agenda de cada edital que ainda tem prazo pela frente.
import type { APIRoute } from "astro";

import { caminho } from "../../lib/caminhos";
import { lerArquivo, type Edital } from "../../lib/editais";
import { gerarIcs } from "../../lib/ics";
import { hojeSaoPaulo } from "../../lib/status";

export function getStaticPaths() {
  const hoje = hojeSaoPaulo();
  return lerArquivo()
    .editais.filter((e) => e.etapas.some((x) => x.data >= hoje))
    .map((edital) => ({ params: { id: edital.id }, props: { edital } }));
}

export const GET: APIRoute = ({ props, site }) => {
  const edital = props.edital as Edital;
  const endereco = new URL(caminho(`edital/${edital.id}`), site).href;
  return new Response(gerarIcs(edital, endereco, hojeSaoPaulo()), {
    headers: { "Content-Type": "text/calendar; charset=utf-8" },
  });
};
