// Status, prazo e ordem calculados pelas datas, com a mesma regra de
// coleta/normalizar.py. Roda no build e de novo no navegador de quem abre a
// página, no fuso America/Sao_Paulo. O status nunca é copiado da fonte.

export const DIAS_ENCERRANDO = 7;
export const LIMITE_AUSENCIAS = 4;

export interface Etapa {
  nome: string;
  data: string; // aaaa-mm-dd
}

export interface DadosStatus {
  etapas: Etapa[];
  data_encerramento: string | null;
  data_abertura: string | null;
  fluxo_continuo: boolean;
  coletas_ausente: number;
  prazo_texto: string | null;
}

export function hojeSaoPaulo(agora: Date = new Date()): string {
  // en-CA formata como aaaa-mm-dd
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/Sao_Paulo",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(agora);
}

export function diasEntre(de: string, ate: string): number {
  return Math.round((Date.parse(`${ate}T00:00:00Z`) - Date.parse(`${de}T00:00:00Z`)) / 86_400_000);
}

export const somarDias = (iso: string, dias: number) =>
  new Date(Date.parse(`${iso}T00:00:00Z`) + dias * 86_400_000).toISOString().slice(0, 10);

export function formatarData(iso: string): string {
  const [ano, mes, dia] = iso.split("-");
  return `${dia}/${mes}/${ano}`;
}

export function encerramento(dados: DadosStatus, hoje: string): string | null {
  if (!dados.etapas.length) return dados.data_encerramento;
  const datas = dados.etapas.map((e) => e.data).sort();
  return datas.find((d) => d >= hoje) ?? datas[datas.length - 1];
}

export function calcularStatus(dados: DadosStatus, hoje: string): string {
  const fim = encerramento(dados, hoje);
  if (fim && fim < hoje) return "encerrado";
  if (dados.coletas_ausente >= LIMITE_AUSENCIAS) return "retirado da fonte";
  if (dados.fluxo_continuo) return "fluxo contínuo";
  if (dados.data_abertura && dados.data_abertura > hoje) return "previsto";
  if (!fim) return "sem prazo informado";
  if (diasEntre(hoje, fim) <= DIAS_ENCERRANDO) return "encerrando";
  return "aberto";
}

export function emAberto(status: string): boolean {
  return status !== "encerrado" && status !== "retirado da fonte";
}

// Texto do prazo para mostrar (e para a prévia do link): nunca o status.
export function textoPrazo(dados: DadosStatus, hoje: string): string {
  const fim = encerramento(dados, hoje);
  if (dados.fluxo_continuo) return fim ? `Fluxo contínuo até ${formatarData(fim)}` : "Fluxo contínuo";
  if (fim) {
    const etapa = dados.etapas.length > 1 && dados.etapas.find((e) => e.data === fim);
    return `Prazo: ${formatarData(fim)}${etapa ? ` (${etapa.nome.toLowerCase()})` : ""}`;
  }
  if (dados.prazo_texto) {
    // "Data-limite ...: fim de março de 2027" -> "fim de março de 2027"
    return `Prazo: ${dados.prazo_texto.replace(/^.*?: /, "")} (sem dia exato)`;
  }
  return "Prazo não informado pela fonte";
}

// Quanto falta, em palavras; vazio quando não há dia marcado ou o edital fechou.
export function textoFalta(dados: DadosStatus, hoje: string): string {
  const fim = encerramento(dados, hoje);
  const status = calcularStatus(dados, hoje);
  if (status === "previsto") return `abre em ${formatarData(dados.data_abertura!)}`;
  if (!fim || !emAberto(status)) return "";
  const dias = diasEntre(hoje, fim);
  if (!dias) return "último dia";
  return dias === 1 ? "falta 1 dia" : `faltam ${dias} dias`;
}

const mesPorExtenso = (iso: string, month: "short" | "long") =>
  new Intl.DateTimeFormat("pt-BR", { month, timeZone: "UTC" }).format(new Date(`${iso}T00:00:00Z`)).replace(".", "");

export const diaMes = (iso: string): [string, string] => [String(Number(iso.slice(8))), mesPorExtenso(iso, "short")];

// [dia, mês] do bloco grande da lista; sem dia, o motivo vai no lugar do mês.
export function blocoData(dados: DadosStatus, hoje: string): [string, string] {
  const fim = encerramento(dados, hoje);
  if (fim) return diaMes(fim);
  return ["", dados.fluxo_continuo ? "fluxo contínuo" : "sem dia marcado"];
}

// Título do trecho da lista em que o edital cai, na mesma ordem de comparar().
export function grupoPrazo(dados: DadosStatus, hoje: string): string {
  const status = calcularStatus(dados, hoje);
  if (!emAberto(status)) return "Encerrados";
  if (status === "fluxo contínuo") return "Fluxo contínuo";
  const fim = encerramento(dados, hoje);
  if (!fim) return "Sem dia marcado";
  const mes = mesPorExtenso(fim, "long");
  return `${mes[0].toUpperCase()}${mes.slice(1)} de ${fim.slice(0, 4)}`;
}

// Como num quadro de horários, o dia aparece uma vez: true em quem repete a data do anterior.
export function repetidas(lista: DadosStatus[], hoje: string): boolean[] {
  const datas = lista.map((d) => `${grupoPrazo(d, hoje)} ${encerramento(d, hoje)}`);
  return datas.map((data, i) => data === datas[i - 1]);
}

// Prazo mais próximo primeiro; depois sem prazo, fluxo contínuo e encerrados
// (do mais recente para o mais antigo).
export function comparar(a: DadosStatus, b: DadosStatus, hoje: string): number {
  const grupo = (d: DadosStatus) => {
    const status = calcularStatus(d, hoje);
    if (!emAberto(status)) return 3;
    if (status === "fluxo contínuo") return 2;
    return encerramento(d, hoje) ? 0 : 1;
  };
  const ga = grupo(a);
  const ordem = (encerramento(a, hoje) ?? "").localeCompare(encerramento(b, hoje) ?? "");
  return ga - grupo(b) || (ga === 3 ? -ordem : ordem);
}

const CLASSES: Record<string, string> = {
  aberto: "s-aberto",
  encerrando: "s-encerrando",
  encerrado: "s-encerrado",
  "fluxo contínuo": "s-fluxo",
  previsto: "s-previsto",
  "retirado da fonte": "s-retirado",
};

export function classeStatus(status: string): string {
  return CLASSES[status] ?? "s-sem-prazo";
}
