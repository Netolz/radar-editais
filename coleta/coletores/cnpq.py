"""Coletor do CNPq: página gov.br "Abertas para Submissão".

Cada chamada é um div.item com o título em h2.headline, o texto em
#parent-fieldname-text, a lista de anexos e a linha
"Inscrições: dd/mm/aaaa a dd/mm/aaaa".
"""

from __future__ import annotations

import re
from datetime import datetime
from urllib.parse import urljoin

from selectolax.lexbor import LexborNode

from coleta.coletores.base import ErroColeta, conferir_marcador, ler_html
from coleta.modelos import Documento, Edital, Etapa, Fonte
from coleta.normalizar import (
    criar_edital,
    encontrar_datas,
    id_estavel,
    interpretar_prazo,
    limpar_espacos,
    numero_ano,
    remover_duplicadas,
)
from coleta.rede import Rede

MAX_PAGINAS = 10
_RE_INSCRICOES = re.compile(r"Inscri[çc][õo]es?\s*:?\s*(.*)", re.IGNORECASE)
_RE_CODIGO_URL = re.compile(r"chamada-n[o°º]?-?(\d{1,4})-(\d{4})", re.IGNORECASE)
_LIMITE_RESUMO = 600


def _resumo(corpo: LexborNode | None) -> str | None:
    if corpo is None:
        return None
    for p in corpo.css("p"):
        texto = limpar_espacos(p.text())
        if len(texto) >= 40:
            if len(texto) > _LIMITE_RESUMO:
                corte = texto.rfind(". ", 0, _LIMITE_RESUMO)
                texto = texto[: corte + 1] if corte > 0 else texto[:_LIMITE_RESUMO].rstrip() + "…"
            return texto
    return None


def _documentos(corpo: LexborNode | None, base: str) -> list[Documento]:
    if corpo is None:
        return []
    docs: dict[str, str] = {}
    for a in corpo.css("li a[href]"):
        url = urljoin(base, a.attributes.get("href") or "")
        if not url.startswith("http"):
            continue
        titulo = limpar_espacos(a.text())
        docs[url] = limpar_espacos(f"{docs.get(url, '')} {titulo}")
    return [Documento(titulo=t or "Documento", url=u) for u, t in docs.items()]


def _texto_inscricoes(corpo: LexborNode | None) -> str | None:
    if corpo is None:
        return None
    for no in corpo.css("li, p"):
        texto = limpar_espacos(no.text())
        m = _RE_INSCRICOES.match(texto)
        if m:
            return limpar_espacos(m.group(1)) or None
    return None


def _codigo(url: str, titulo: str) -> str | None:
    m = _RE_CODIGO_URL.search(url)
    if m:
        return f"{m.group(2)}-{int(m.group(1))}"
    na = numero_ano(titulo)
    return f"{na[1]}-{na[0]}" if na else None


def extrair(html: str, fonte: Fonte, agora: datetime, url_pagina: str) -> list[Edital]:
    """Lê uma página da lista e devolve os editais dela."""
    conferir_marcador(html, fonte.marcador, url_pagina)
    arvore = ler_html(html)
    editais = []
    for item in arvore.css("div.item"):
        link = item.css_first("h2.headline a[href]")
        if link is None:
            continue
        titulo = limpar_espacos(link.text())
        url = urljoin(url_pagina, link.attributes.get("href") or "")
        corpo = item.css_first("#parent-fieldname-text")

        texto_prazo = _texto_inscricoes(corpo)
        prazo = interpretar_prazo(texto_prazo)
        datas = encontrar_datas(texto_prazo)
        data_abertura = datas[0] if len(datas) >= 2 else None
        etapas = [Etapa(nome="Inscrições", data=datas[-1])] if datas else []

        editais.append(
            criar_edital(
                fonte=fonte,
                agora=agora,
                id=id_estavel(fonte.id, codigo=_codigo(url, titulo), url=url),
                titulo=titulo,
                url=url,
                resumo=_resumo(corpo),
                data_abertura=data_abertura,
                etapas=etapas,
                prazo=prazo,
                documentos=_documentos(corpo, url_pagina),
            )
        )
    return editais


def proxima_pagina(html: str, url_pagina: str) -> str | None:
    """Só a paginação de verdade da lista (b_start).

    O link "Próximo »" do gov.br sem b_start leva para a página vizinha do
    site (outra seção), não para a continuação da lista.
    """
    arvore = ler_html(html)
    for a in arvore.css("a.next[href], .pagination a[href], nav a[href]"):
        href = a.attributes.get("href") or ""
        if "b_start" in href and "próximo" in limpar_espacos(a.text()).lower():
            return urljoin(url_pagina, href)
    return None


def coletar(fonte: Fonte, rede: Rede, agora: datetime) -> list[Edital]:
    editais: list[Edital] = []
    for url_inicial in fonte.urls:
        url: str | None = url_inicial
        vistas: set[str] = set()
        while url and url not in vistas:
            if len(vistas) >= MAX_PAGINAS:
                raise ErroColeta(f"mais de {MAX_PAGINAS} páginas em {url_inicial}")
            vistas.add(url)
            resposta = rede.baixar(url)
            editais.extend(extrair(resposta.texto, fonte, agora, resposta.url))
            url = proxima_pagina(resposta.texto, resposta.url)
    return remover_duplicadas(editais)
