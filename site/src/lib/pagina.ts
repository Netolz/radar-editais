// Atualiza a página com a data de hoje de quem está vendo: o HTML foi gerado no
// último build e pode ter ficado para trás. `el` é o elemento com data-e.
import type { ItemLista } from "./filtros.ts";
import { blocoData, calcularStatus, classeStatus, emAberto, repetidas, textoFalta, textoPrazo } from "./status.ts";

export function atualizar(el: HTMLElement, hoje: string): ItemLista {
  const item: ItemLista = JSON.parse(el.dataset.e!);
  const status = calcularStatus(item, hoje);
  const selo = el.querySelector("[data-selo]")!;
  selo.textContent = status;
  selo.className = `selo ${classeStatus(status)}`;
  el.querySelector("[data-prazo]")!.textContent = textoPrazo(item, hoje);
  el.querySelector("[data-falta]")!.textContent = textoFalta(item, hoje);
  [el.querySelector("[data-dia]")!.textContent, el.querySelector("[data-mes]")!.textContent] = blocoData(item, hoje);
  const agenda = el.querySelector<HTMLElement>("[data-agenda]");
  if (agenda) agenda.hidden = !emAberto(status);
  return item;
}

export function marcarRepetidas(visiveis: { li: HTMLElement; dados: ItemLista }[], hoje: string) {
  const repete = repetidas(visiveis.map((v) => v.dados), hoje);
  visiveis.forEach(({ li }, i) => li.classList.toggle("repete", repete[i]));
}
