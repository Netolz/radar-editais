// Cálculo do status pelas datas, igual ao de coleta/normalizar.py.
// Roda no build e de novo no navegador de quem abre a página, com o relógio dela,
// no fuso America/Sao_Paulo. O status nunca é copiado da fonte.

export const DIAS_ENCERRANDO = 7;
export const LIMITE_AUSENCIAS = 4;

export interface DadosStatus {
  etapas: string[]; // datas ISO (aaaa-mm-dd)
  data_encerramento: string | null;
  data_abertura: string | null;
  fluxo_continuo: boolean;
  coletas_ausente: number;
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

function diasEntre(de: string, ate: string): number {
  return Math.round((Date.parse(`${ate}T00:00:00Z`) - Date.parse(`${de}T00:00:00Z`)) / 86_400_000);
}

export function encerramento(dados: DadosStatus, hoje: string): string | null {
  if (!dados.etapas.length) return dados.data_encerramento;
  const datas = [...dados.etapas].sort();
  return datas.find((d) => d >= hoje) ?? datas[datas.length - 1];
}

export function calcularStatus(dados: DadosStatus, hoje: string = hojeSaoPaulo()): string {
  const fim = encerramento(dados, hoje);
  if (fim && fim < hoje) return "encerrado";
  if (dados.coletas_ausente >= LIMITE_AUSENCIAS) return "retirado da fonte";
  if (dados.fluxo_continuo) return "fluxo contínuo";
  if (dados.data_abertura && dados.data_abertura > hoje) return "previsto";
  if (!fim) return "sem prazo informado";
  if (diasEntre(hoje, fim) <= DIAS_ENCERRANDO) return "encerrando";
  return "aberto";
}

export function classeStatus(status: string): string {
  return (
    {
      aberto: "s-aberto",
      encerrando: "s-encerrando",
      encerrado: "s-encerrado",
      "fluxo contínuo": "s-fluxo",
      previsto: "s-previsto",
      "sem prazo informado": "s-sem-prazo",
      "retirado da fonte": "s-retirado",
    } as Record<string, string>
  )[status] ?? "s-sem-prazo";
}

// Atualiza os selos de status da página com a data de hoje de quem está vendo.
export function atualizarSelos(raiz: ParentNode = document): void {
  const hoje = hojeSaoPaulo();
  raiz.querySelectorAll<HTMLElement>("[data-status]").forEach((el) => {
    const dados: DadosStatus = JSON.parse(el.dataset.status ?? "{}");
    const status = calcularStatus(dados, hoje);
    el.textContent = status;
    el.className = `selo ${classeStatus(status)}`;
  });
}
