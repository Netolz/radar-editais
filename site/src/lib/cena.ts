// A cena do alto das páginas internas (Cena.astro): os pontos na data de quem está vendo,
// porque o HTML pode ser de ontem, e quais deles ficam acesos.
import { raios } from "./radar.ts";
import { diaMes, diasEntre, DIAS_ENCERRANDO, hojeSaoPaulo } from "./status.ts";

const hoje = hojeSaoPaulo();
const so = document.querySelector<HTMLElement>("[data-cena]")?.dataset.cena; // na página de um edital, só ele
const mira = document.querySelector<HTMLElement>("[data-cena] .mira");
const pontos = [...document.querySelectorAll<HTMLElement>("[data-cena] .ponto")]
  .map((el) => ({ el, fim: el.dataset.fins!.split(" ").find((d) => d >= hoje) }))
  .filter(({ el, fim }) => !(el.hidden = !fim))
  .sort((a, b) => a.fim!.localeCompare(b.fim!));

const dias = pontos.map(({ fim }) => diasEntre(hoje, fim!));
raios(dias).forEach((f, i) => {
  const { el, fim } = pontos[i];
  el.style.setProperty("--f", f.toFixed(4));
  el.classList.toggle("perto", dias[i] <= DIAS_ENCERRANDO);
  if (!so) el.dataset.quando = diaMes(fim!).join(" ");
});

// Acende os escolhidos, apaga os outros e aponta o prazo mais próximo entre os acesos.
export function acender(quais: (ponto: HTMLElement) => boolean) {
  for (const { el } of pontos) el.classList.toggle("fora", !quais(el));
  const primeiro = pontos.find(({ el }) => !el.classList.contains("fora"))?.el;
  if (!mira) return;
  mira.hidden = !primeiro;
  if (!primeiro) return;
  for (const v of ["--f", "--t"]) mira.style.setProperty(v, primeiro.style.getPropertyValue(v));
}
acender((ponto) => !so || ponto.dataset.id === so);
