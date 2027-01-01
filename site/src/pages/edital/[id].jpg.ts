// Imagem de prévia de cada edital em aberto; os outros usam a geral (previa.jpg).
// shortcut: uma imagem leva uns 0,15 s e 60 KB; acima de uns mil abertos, gerar só as que mudaram.
import type { APIRoute } from "astro";

import { abertosHoje, lerArquivo, type Edital } from "../../lib/editais";
import { previa } from "../../lib/previa";
import { hojeSaoPaulo } from "../../lib/status";

export function getStaticPaths() {
  return abertosHoje(lerArquivo().editais).map((edital) => ({ params: { id: edital.id }, props: { edital } }));
}

export const GET: APIRoute = async ({ props }) =>
  new Response(new Uint8Array(await previa(props.edital as Edital, hojeSaoPaulo())), {
    headers: { "Content-Type": "image/jpeg" },
  });
