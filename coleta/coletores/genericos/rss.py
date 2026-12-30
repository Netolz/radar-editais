"""Coletor genérico para fontes com RSS (quase todas em WordPress).

O feed dá título, link, data de publicação e texto; o prazo é procurado
primeiro no texto do feed e, se não estiver lá, na página do edital.
"""

from __future__ import annotations

import html as html_padrao
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime

from coleta.coletores.base import (
    ErroColeta,
    conferir_marcador,
    conferir_prazos,
    cortar_resumo,
    ler_html,
    link_de_edital,
)
from coleta.coletores.genericos.govbr import titulo_ignorado
from coleta.coletores.genericos.paginas import abrir_pagina
from coleta.coletores.prazos import achar_prazos, linhas_visiveis
from coleta.modelos import Edital, Fonte
from coleta.normalizar import FUSO, criar_edital, id_estavel, limpar_espacos, remover_duplicadas
from coleta.rede import PaginaRecusada, Rede

MAX_PAGINAS = 10
ITENS_POR_PAGINA = 10  # padrão do WordPress
_CONTEUDO = "{http://purl.org/rss/1.0/modules/content/}encoded"
# frase que o WordPress põe no fim de cada item do feed
_RE_RODAPE = re.compile(r"^(?:O post .+ apareceu primeiro em|The post .+ appeared first on)\b")
_RE_RETICENCIAS = re.compile(r"\s*\[(?:…|\.\.\.)\]\s*$")


@dataclass
class ItemFeed:
    titulo: str
    url: str
    publicado: datetime | None
    linhas: list[str]


def _data(texto: str | None) -> datetime | None:
    try:
        data = parsedate_to_datetime((texto or "").strip())
    except (TypeError, ValueError):
        return None
    return data if data.tzinfo else data.replace(tzinfo=FUSO)


def _linhas(conteudo: str | None) -> list[str]:
    if not (conteudo or "").strip():
        return []
    linhas = linhas_visiveis(ler_html(conteudo).body)
    return [_RE_RETICENCIAS.sub("…", linha) for linha in linhas if not _RE_RODAPE.match(linha)]


def ler_feed(texto: str, url: str) -> list[ItemFeed]:
    # feed de verdade não declara DTD nem entidades (e elas podem travar o leitor)
    if "<!DOCTYPE" in texto[:2000].upper() or "<!ENTITY" in texto.upper():
        raise ErroColeta(f"RSS com declaração inesperada em {url}")
    try:
        raiz = ET.fromstring(texto.lstrip("\ufeff \r\n\t").encode("utf-8"))
    except ET.ParseError as erro:
        raise ErroColeta(f"RSS inválido em {url}: {erro}") from erro
    itens = []
    for no in raiz.iter("item"):
        itens.append(
            ItemFeed(
                titulo=limpar_espacos(html_padrao.unescape(no.findtext("title") or "")),
                url=limpar_espacos(no.findtext("link")),
                publicado=_data(no.findtext("pubDate")),
                linhas=_linhas(no.findtext(_CONTEUDO)) or _linhas(no.findtext("description")),
            )
        )
    return itens


def montar(item: ItemFeed, fonte: Fonte, rede: Rede, agora: datetime) -> Edital:
    prazos = achar_prazos(item.linhas, agora.date())
    resumo = next((cortar_resumo(linha) for linha in item.linhas if len(linha) >= 40), None)
    falhou = False
    if fonte.opcoes.abrir_paginas and not prazos.achou:
        pagina = abrir_pagina(item.url, item.titulo, rede, agora.date())
        prazos, falhou = pagina.prazos, pagina.falhou
        resumo = resumo or pagina.resumo
    return criar_edital(
        fonte=fonte,
        agora=agora,
        id=id_estavel(fonte.id, url=item.url, titulo=item.titulo),
        titulo=item.titulo,
        url=item.url,
        resumo=resumo,
        data_abertura=prazos.abertura,
        etapas=prazos.etapas,
        prazo=prazos.prazo,
        texto_classificacao=" ".join(item.linhas)[:3000] or resumo,
        incompleto=falhou,
    )


def baixar_feed(url: str, fonte: Fonte, rede: Rede, limite: datetime | None) -> list[ItemFeed]:
    """Itens de todas as páginas do feed.

    O WordPress entrega só os 10 mais novos por página: parar na primeira faria
    o 11º edital aberto ser dado como "retirado da fonte".
    """
    itens: dict[str, ItemFeed] = {}
    for pagina in range(1, MAX_PAGINAS + 1):
        endereco = url if pagina == 1 else f"{url}{'&' if '?' in url else '?'}paged={pagina}"
        try:
            resposta = rede.baixar(endereco, seguir_meta_refresh=False)
        except PaginaRecusada:
            if pagina == 1:
                raise
            break  # 404: a página anterior era a última
        conferir_marcador(resposta.texto, fonte.marcador_de(url), endereco)
        lidos = ler_feed(resposta.texto, endereco)
        novos = [i for i in lidos if i.url not in itens]
        itens.update({i.url: i for i in novos})
        if len(lidos) < ITENS_POR_PAGINA or not novos:
            break
        if limite and lidos[-1].publicado and lidos[-1].publicado < limite:
            break  # do mais novo para o mais velho: daqui em diante, só antigos
    else:
        raise ErroColeta(f"mais de {MAX_PAGINAS} páginas em {url}; use opcoes.idade_maxima_dias")
    return list(itens.values())


def coletar(fonte: Fonte, rede: Rede, agora: datetime) -> list[Edital]:
    opcoes = fonte.opcoes
    limite = agora - timedelta(days=opcoes.idade_maxima_dias) if opcoes.idade_maxima_dias else None
    editais = []
    for url in fonte.urls:
        for item in baixar_feed(url, fonte, rede, limite):
            if not link_de_edital(item.titulo, item.url):
                continue
            if titulo_ignorado(item.titulo, opcoes.ignorar_titulos):
                continue
            if limite and item.publicado and item.publicado < limite:
                continue
            editais.append(montar(item, fonte, rede, agora))
    editais = remover_duplicadas(editais)
    if opcoes.exigir_prazo:
        conferir_prazos(editais, fonte.id)
    return editais
