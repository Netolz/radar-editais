"""Normalização: datas brasileiras, prazos, etapas, status, ids e duplicadas.

O status é sempre calculado aqui, a partir das datas; nunca é copiado da fonte.
Prazo que não vira data exata fica em prazo_texto, com prazo_precisao, e o
status vira "sem prazo informado". Nada de inventar dia.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Collection, Iterable
from urllib.parse import parse_qsl, urlencode, urlsplit
from zoneinfo import ZoneInfo

from coleta.classificar import (
    abrangencia_no_titulo,
    classificar_publico,
    classificar_temas,
    classificar_tipo_apoio,
)
from coleta.modelos import Documento, Edital, Etapa, Fonte

FUSO = ZoneInfo("America/Sao_Paulo")
DIAS_ENCERRANDO = 7
LIMITE_AUSENCIAS = 4

MESES = {
    "janeiro": 1,
    "fevereiro": 2,
    "marco": 3,
    "abril": 4,
    "maio": 5,
    "junho": 6,
    "julho": 7,
    "agosto": 8,
    "setembro": 9,
    "outubro": 10,
    "novembro": 11,
    "dezembro": 12,
}

# dd/mm/aaaa ou dd/mm/aa; com ponto, só com ano de 4 dígitos ("1.2.26" não é data)
_RE_DATA_BARRA = re.compile(r"(?<![\d/.])(\d{1,2})/(\d{1,2})/(\d{4}|\d{2})(?![\d/])")
_RE_DATA_PONTO = re.compile(r"(?<![\d.])(\d{1,2})\.(\d{1,2})\.(\d{4})(?!\.?\d)")
_RE_DATA_EXTENSO = re.compile(r"\b(\d{1,2})\s*(?:º|°|o)?\s+de\s+([a-z]+)\s+de\s+(\d{4})\b")
# "março de 2027", "março 2027", "março/2027" e "03/2027": só o mês, sem dia
_RE_MES_ANO = re.compile(r"\b([a-z]+)(?:\s*/\s*|\s+de\s+|\s+)(\d{4})\b")
_RE_MES_NUMERICO = re.compile(r"(?<![\d/.])(0?[1-9]|1[0-2])/(\d{4})(?![\d/])")
# "nº 31/2026", "N° 5/2026", "n.º 2/2026", "No. 7/2026". O "n" precisa começar a
# palavra: senão "Region 1/2027" viraria o número 1/2027 e fundiria editais diferentes.
_RE_NUMERO_ANO = re.compile(r"\bn(?:º|°|\.º|\.°|o\.|\.)\s*(\d{1,4})\s*/\s*(\d{4})", re.IGNORECASE)


def agora_sp() -> datetime:
    return datetime.now(FUSO).replace(microsecond=0)


def sem_acento(texto: str) -> str:
    decomposto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in decomposto if not unicodedata.combining(c))


def limpar_espacos(texto: str | None) -> str:
    return " ".join((texto or "").replace("\xa0", " ").split())


def _montar_data(dia: int, mes: int, ano: int) -> date | None:
    if ano < 100:
        ano += 2000
    try:
        return date(ano, mes, dia)
    except ValueError:
        return None


def encontrar_datas(texto: str | None) -> list[date]:
    """Todas as datas exatas do texto, na ordem em que aparecem."""
    if not texto:
        return []
    normal = sem_acento(limpar_espacos(texto)).lower()
    achadas: list[tuple[int, date]] = []
    for regex in (_RE_DATA_BARRA, _RE_DATA_PONTO):
        for m in regex.finditer(normal):
            d = _montar_data(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            if d:
                achadas.append((m.start(), d))
    for m in _RE_DATA_EXTENSO.finditer(normal):
        mes = MESES.get(m.group(2))
        if mes:
            d = _montar_data(int(m.group(1)), mes, int(m.group(3)))
            if d:
                achadas.append((m.start(), d))
    return [d for _, d in sorted(achadas)]


def parse_data_br(texto: str | None) -> date | None:
    """Primeira data exata do texto ("15/01/2027", "1º de março de 2027")."""
    datas = encontrar_datas(texto)
    return datas[0] if datas else None


@dataclass(frozen=True)
class Prazo:
    """O que dá para tirar de um texto de prazo, sem inventar nada."""

    texto: str | None
    precisao: str  # dia | mes | indefinido
    fluxo_continuo: bool = False
    datas: tuple[date, ...] = field(default_factory=tuple)


def interpretar_prazo(texto: str | None) -> Prazo:
    limpo = limpar_espacos(texto) or None
    if not limpo:
        return Prazo(texto=None, precisao="indefinido")
    normal = sem_acento(limpo).lower()
    datas = tuple(encontrar_datas(limpo))
    if "fluxo continuo" in normal:
        # "fluxo contínuo até 30/06/2027": o fluxo tem fim, e a data vira etapa
        precisao = "dia" if datas else "indefinido"
        return Prazo(texto=limpo, precisao=precisao, fluxo_continuo=True, datas=datas)
    if datas:
        return Prazo(texto=limpo, precisao="dia", datas=datas)
    so_mes = _RE_MES_NUMERICO.search(normal) or any(
        m.group(1) in MESES for m in _RE_MES_ANO.finditer(normal)
    )
    return Prazo(texto=limpo, precisao="mes" if so_mes else "indefinido")


def escolher_encerramento(etapas: Iterable[Etapa], hoje: date) -> date | None:
    """A próxima etapa a vencer; depois da última, fica a data dela."""
    datas = sorted(e.data for e in etapas)
    if not datas:
        return None
    for d in datas:
        if d >= hoje:
            return d
    return datas[-1]


def calcular_status(
    *,
    data_encerramento: date | None,
    data_abertura: date | None,
    fluxo_continuo: bool,
    coletas_ausente: int,
    hoje: date,
) -> str:
    if data_encerramento and data_encerramento < hoje:
        return "encerrado"
    if coletas_ausente >= LIMITE_AUSENCIAS:
        return "retirado da fonte"
    if fluxo_continuo:
        return "fluxo contínuo"
    if data_abertura and data_abertura > hoje:
        return "previsto"
    if data_encerramento is None:
        return "sem prazo informado"
    if (data_encerramento - hoje).days <= DIAS_ENCERRANDO:
        return "encerrando"
    return "aberto"


def url_canonica(url: str) -> str:
    """Forma única de uma URL, para comparar e gerar ids (não para exibir)."""
    partes = urlsplit(url.strip())
    host = (partes.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    caminho = partes.path.rstrip("/") or "/"
    consulta = [(k, v) for k, v in parse_qsl(partes.query) if not k.lower().startswith("utm_")]
    resultado = f"https://{host}{caminho}"
    if consulta:
        resultado += "?" + urlencode(sorted(consulta))
    return resultado


def slug(texto: str, limite: int = 80) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", sem_acento(texto).lower()).strip("-")
    return base[:limite].strip("-")


def id_estavel(
    fonte_id: str,
    *,
    codigo: str | None = None,
    url: str | None = None,
    titulo: str | None = None,
) -> str:
    """id do código da fonte; senão da URL canônica; título só em último caso."""
    prefixo = slug(fonte_id)
    if codigo and slug(codigo):
        return f"{prefixo}-{slug(codigo)}"
    if url:
        segmentos = [s for s in urlsplit(url_canonica(url)).path.split("/") if s]
        if segmentos and slug(segmentos[-1]):
            return f"{prefixo}-{slug(segmentos[-1])}"
    if titulo and slug(titulo):
        return f"{prefixo}-{slug(titulo)}"
    raise ValueError("sem código, URL ou título para gerar o id")


def numero_ano(titulo: str) -> tuple[int, int] | None:
    """Número e ano da chamada no título ("nº 31/2026" -> (31, 2026))."""
    m = _RE_NUMERO_ANO.search(titulo)
    return (int(m.group(1)), int(m.group(2))) if m else None


_GENERICAS = {
    "chamada", "chamadas", "edital", "publica", "publico", "interna", "selecao", "processo", "para",
    "retificada", "retificado", "retificacao", "prorrogada", "prorrogado", "com", "das", "dos",
}  # fmt: skip


def titulos_compativeis(a: str, b: str) -> bool:
    """Mesmo número/ano só é a mesma chamada se os títulos não falam de coisas diferentes.

    A Embrapii tem três séries com "nº 01/2026" (Centro de Competência, Unidades
    e Chamada Interna): o número sozinho fundiria editais diferentes.
    """
    pa, pb = (
        {p for p in re.findall(r"[a-z]{3,}", sem_acento(t).lower()) if p not in _GENERICAS}
        for t in (a, b)
    )
    menor = min(pa, pb, key=len)
    return not menor or len(pa & pb) / len(menor) >= 0.7


def calcular_hash(
    *,
    titulo: str,
    url: str,
    resumo: str | None,
    data_abertura: date | None,
    etapas: Iterable[Etapa],
    prazo_texto: str | None,
    fluxo_continuo: bool,
    documentos: Iterable[Documento],
) -> str:
    """Impressão digital do conteúdo do edital; muda quando há retificação."""
    conteudo = {
        "titulo": titulo,
        "url": url_canonica(url),
        "resumo": resumo,
        "data_abertura": data_abertura.isoformat() if data_abertura else None,
        "etapas": [[e.nome, e.data.isoformat()] for e in sorted(etapas, key=lambda e: e.data)],
        "prazo_texto": prazo_texto,
        "fluxo_continuo": fluxo_continuo,
        "documentos": sorted(d.url for d in documentos),
    }
    texto = json.dumps(conteudo, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:32]


def criar_edital(
    *,
    fonte: Fonte,
    agora: datetime,
    id: str,
    titulo: str,
    url: str,
    resumo: str | None = None,
    data_abertura: date | None = None,
    etapas: Iterable[Etapa] = (),
    prazo: Prazo | None = None,
    documentos: Iterable[Documento] = (),
    abrangencia: list[str] | None = None,
    temas: list[str] | None = None,
    publico_alvo: list[str] | None = None,
    tipo_apoio: list[str] | None = None,
    orgao: str | None = None,
    texto_classificacao: str | None = None,
) -> Edital:
    """Monta um Edital validado, com encerramento, status e hash calculados.

    Tema, público, tipo de apoio e abrangência: o que o coletor passar (campo
    próprio da fonte) tem preferência; senão, palavras-chave no título e no
    texto; por último, o padrão da fonte.
    """
    hoje = agora.astimezone(FUSO).date()
    etapas = sorted(etapas, key=lambda e: e.data)
    documentos = list(documentos)
    prazo = prazo or Prazo(texto=None, precisao="indefinido")
    titulo = limpar_espacos(titulo)
    resumo = limpar_espacos(resumo) or None
    if not (etapas or prazo.fluxo_continuo) and "fluxo continuo" in sem_acento(titulo).lower():
        prazo = Prazo(texto=titulo, precisao="indefinido", fluxo_continuo=True)
    base = texto_classificacao or resumo
    if temas is None:
        achados = classificar_temas(titulo, base)
        temas = list(fonte.temas_padrao) + [t for t in achados if t not in fonte.temas_padrao]
    if not publico_alvo:
        publico_alvo = (
            classificar_publico(titulo)
            or list(fonte.publico_fixo)
            or classificar_publico(titulo, base)
            or list(fonte.publico_padrao)
        )
    if not tipo_apoio:
        tipo_apoio = classificar_tipo_apoio(titulo, base) or list(fonte.tipo_apoio_padrao)
    if not abrangencia:
        abrangencia = abrangencia_no_titulo(titulo) or [fonte.abrangencia_padrao]
    data_encerramento = escolher_encerramento(etapas, hoje)
    precisao = "dia" if etapas else ("indefinido" if prazo.precisao == "dia" else prazo.precisao)
    status = calcular_status(
        data_encerramento=data_encerramento,
        data_abertura=data_abertura,
        fluxo_continuo=prazo.fluxo_continuo,
        coletas_ausente=0,
        hoje=hoje,
    )
    return Edital(
        id=id,
        fonte_id=fonte.id,
        titulo=titulo,
        url=url,
        orgao=orgao or fonte.nome,
        resumo=resumo,
        data_abertura=data_abertura,
        etapas=etapas,
        data_encerramento=data_encerramento,
        prazo_texto=prazo.texto,
        prazo_precisao=precisao,
        fluxo_continuo=prazo.fluxo_continuo,
        status=status,
        tipo_apoio=tipo_apoio,
        publico_alvo=publico_alvo,
        temas=temas,
        abrangencia=abrangencia,
        documentos=documentos,
        coletado_em=agora,
        atualizado_em=agora,
        visto_pela_ultima_vez=agora,
        hash_conteudo=calcular_hash(
            titulo=titulo,
            url=url,
            resumo=resumo,
            data_abertura=data_abertura,
            etapas=etapas,
            prazo_texto=prazo.texto,
            fluxo_continuo=prazo.fluxo_continuo,
            documentos=documentos,
        ),
        extraido_por="regra",
    )


def _juntar_documentos(a: list[Documento], b: list[Documento]) -> list[Documento]:
    vistos = {url_canonica(d.url) for d in a}
    extras = [d for d in b if url_canonica(d.url) not in vistos]
    return a + extras


def remover_duplicadas(editais: Iterable[Edital]) -> list[Edital]:
    """Mesmo id, mesma URL canônica ou mesmo número/ano + órgão viram um só.

    O número/ano só vale entre títulos compatíveis (ver titulos_compativeis).
    """
    resultado: list[Edital] = []
    indice: dict[tuple, int] = {}
    mesmo_numero: dict[tuple, list[int]] = {}
    for edital in editais:
        chaves: list[tuple] = [("id", edital.id), ("url", url_canonica(edital.url))]
        posicao = next((indice[c] for c in chaves if c in indice), None)
        na = numero_ano(edital.titulo)
        if na:
            chave = ("numero", edital.orgao, *na)
            if posicao is None:
                posicao = next(
                    (
                        i
                        for i in mesmo_numero.get(chave, [])
                        if titulos_compativeis(resultado[i].titulo, edital.titulo)
                    ),
                    None,
                )
        if posicao is None:
            posicao = len(resultado)
            resultado.append(edital)
        else:
            primeiro = resultado[posicao]
            docs = _juntar_documentos(primeiro.documentos, edital.documentos)
            resultado[posicao] = primeiro.model_copy(update={"documentos": docs})
        for c in chaves:
            indice.setdefault(c, posicao)
        if na:
            mesmo_numero.setdefault(chave, []).append(posicao)
    return resultado


def recalcular_status(edital: Edital, hoje: date) -> Edital:
    data_encerramento = (
        escolher_encerramento(edital.etapas, hoje) if edital.etapas else edital.data_encerramento
    )
    status = calcular_status(
        data_encerramento=data_encerramento,
        data_abertura=edital.data_abertura,
        fluxo_continuo=edital.fluxo_continuo,
        coletas_ausente=edital.coletas_ausente,
        hoje=hoje,
    )
    return edital.model_copy(update={"data_encerramento": data_encerramento, "status": status})


def mesclar(
    anteriores: Iterable[Edital],
    coletados: dict[str, list[Edital]],
    agora: datetime,
    vistos_em_outra_fonte: Collection[str] = (),
) -> list[Edital]:
    """Junta a coleta desta execução com o arquivo anterior.

    `coletados` só traz as fontes cuja coleta deu certo. Edital nunca é
    apagado: o que sumiu de uma fonte que deu certo ganha mais uma ausência;
    fonte que falhou não mexe em nada (coleta que falhou não conta). Quem ainda
    está em outra fonte (`vistos_em_outra_fonte`, ver duplicadas.py) não sumiu.
    """
    hoje = agora.astimezone(FUSO).date()
    antigos = {e.id: e for e in anteriores}
    resultado = dict(antigos)
    for fonte_id, novos in coletados.items():
        ids_novos = set()
        for novo in novos:
            ids_novos.add(novo.id)
            antigo = antigos.get(novo.id)
            if antigo:
                mudou = antigo.hash_conteudo != novo.hash_conteudo
                novo = novo.model_copy(
                    update={
                        "coletado_em": antigo.coletado_em,
                        "atualizado_em": agora if mudou else antigo.atualizado_em,
                        # refeito a cada execução por ligar_fontes (duplicadas.py)
                        "tambem_divulgado_por": antigo.tambem_divulgado_por,
                    }
                )
            resultado[novo.id] = novo.model_copy(
                update={"visto_pela_ultima_vez": agora, "coletas_ausente": 0}
            )
        for antigo in antigos.values():
            if antigo.fonte_id == fonte_id and antigo.id not in ids_novos:
                resultado[antigo.id] = antigo.model_copy(
                    update={"coletas_ausente": antigo.coletas_ausente + 1}
                )
    for id_visto in vistos_em_outra_fonte:
        if id_visto in resultado:
            resultado[id_visto] = resultado[id_visto].model_copy(
                update={"visto_pela_ultima_vez": agora, "coletas_ausente": 0}
            )
    return [recalcular_status(resultado[i], hoje) for i in sorted(resultado)]
