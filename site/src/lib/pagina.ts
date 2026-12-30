// Atualiza a página com a data de hoje de quem está vendo: o HTML foi gerado no
// último build e pode ter ficado para trás. `el` é o elemento com data-e.
import type { ItemLista } from "./filtros.ts";
import { calcularStatus, classeStatus, emAberto, textoPrazo } from "./status.ts";

export function atualizar(el: HTMLElement, hoje: string): ItemLista {
  const item: ItemLista = JSON.parse(el.dataset.e!);
  const status = calcularStatus(item, hoje);
  const selo = el.querySelector("[data-selo]")!;
  selo.textContent = status;
  selo.className = `selo ${classeStatus(status)}`;
  el.querySelector("[data-prazo]")!.textContent = textoPrazo(item, hoje);
  const agenda = el.querySelector<HTMLElement>("[data-agenda]");
  if (agenda) agenda.hidden = !emAberto(status);
  return item;
}
