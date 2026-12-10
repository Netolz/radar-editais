// Monta links a partir da base do site (/radar-editais/), para nenhum link quebrar
// no GitHub Pages.
const BASE = import.meta.env.BASE_URL.replace(/\/+$/, "");

export function caminho(rota: string = ""): string {
  const limpa = rota.replace(/^\/+/, "");
  if (!limpa) return `${BASE}/`;
  return `${BASE}/${limpa}${limpa.endsWith("/") || limpa.includes(".") ? "" : "/"}`;
}
