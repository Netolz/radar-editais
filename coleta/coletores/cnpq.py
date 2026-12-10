"""Coletor do CNPq: página gov.br "Abertas para Submissão".

Cada chamada é um div.item com o título em h2.headline, o texto em
#parent-fieldname-text, a lista de anexos e a linha
"Inscrições: dd/mm/aaaa a dd/mm/aaaa". Uma prorrogação pode vir numa linha
separada ("Prorrogação das inscrições até ..."): vale a data mais tardia.
"""

from __future__ import annotations

import re
from datetime import datetime
from urllib.parse import parse_qsl, urljoin, urlsplit

from selectolax.lexbor import LexborNode

from coleta.coletores.base import (
    ErroColeta,
    conferir_marcador,
    conferir_prazos,
    ler_html,
    link_de_edital,
)
from coleta.modelos import Documento, Edital, Etapa, Fonte
from coleta.normalizar import (
    Prazo,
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
_RE_PRORROGACAO = re.compile(r"^(prorroga|novo prazo|nova data)", re.IGNORECASE)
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


def _textos_prazo(corpo: LexborNode | None) -> tuple[str | None, list[str]]:
    """A linha "Inscrições: ..." e as linhas de prorrogação, se houver."""
    if corpo is None:
        return None, []
    inscricoes = None
    prorrogacoes: list[str] = []
    for no in corpo.css("li, p"):
        texto = limpar_espacos(no.text())
        m = _RE_INSCRICOES.match(texto)
        if m and inscricoes is None:
            inscricoes = limpar_espacos(m.group(1)) or None
        elif _RE_PRORROGACAO.match(texto) and texto not in prorrogacoes:
            prorrogacoes.append(texto)
    return inscricoes, prorrogacoes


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
        if not link_de_edital(titulo, url):
            continue
        corpo = item.css_first("#parent-fieldname-text")

        inscricoes, prorrogacoes = _textos_prazo(corpo)
        datas_inscricoes = encontrar_datas(inscricoes)
        datas_prorrogacao = [d for t in prorrogacoes for d in encontrar_datas(t)]
        data_abertura = datas_inscricoes[0] if len(datas_inscricoes) >= 2 else None
        candidatas_fim = datas_inscricoes[-1:] + datas_prorrogacao
        etapas = [Etapa(nome="Inscrições", data=max(candidatas_fim))] if candidatas_fim else []
        base = interpretar_prazo(inscricoes)
        texto_prazo = "; ".join(t for t in [inscricoes, *prorrogacoes] if t) or None
        prazo = Prazo(
            texto=texto_prazo,
            precisao=base.precisao,
            fluxo_continuo=base.fluxo_continuo,
            datas=tuple(candidatas_fim),
        )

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


def _b_start(url: str) -> int | None:
    for chave, valor in parse_qsl(urlsplit(url).query):
        if chave in ("b_start:int", "b_start") and valor.isdigit():
            return int(valor)
    return None


def proxima_pagina(html: str, url_pagina: str) -> str | None:
    """Continuação da lista: o link com o menor b_start depois do atual.

    O texto do link não importa ("Próximo", "2", "»"). O "Próximo »" do gov.br
    sem b_start leva para a página vizinha do site, não para a lista, e é
    ignorado.
    """
    atual = _b_start(url_pagina) or 0
    caminho = urlsplit(url_pagina).path.rstrip("/")
    candidatos = []
    for a in ler_html(html).css("a[href]"):
        href = urljoin(url_pagina, a.attributes.get("href") or "")
        inicio = _b_start(href)
        if inicio is not None and inicio > atual and urlsplit(href).path.rstrip("/") == caminho:
            candidatos.append((inicio, href))
    return min(candidatos)[1] if candidatos else None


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
    editais = remover_duplicadas(editais)
    conferir_prazos(editais, fonte.id)
    return editais
