"""Coletor genérico para listas de editais dos sites gov.br (Plone).

No fontes.yaml, `opcoes.seletor` diz quais links da página são editais, ou
`opcoes.secao` dá o título da seção em que eles estão ("Editais Abertos").
O prazo vem da página de cada edital.
"""

from __future__ import annotations

import re
from datetime import datetime
from urllib.parse import urljoin

from selectolax.lexbor import LexborHTMLParser, LexborNode

from coleta.classificar import classificar_publico
from coleta.coletores.base import (
    ErroColeta,
    conferir_marcador,
    conferir_prazos,
    ler_html,
    link_de_edital,
    proxima_pagina,
)
from coleta.coletores.genericos.paginas import PaginaEdital, abrir_pagina
from coleta.modelos import Edital, Fonte
from coleta.normalizar import (
    criar_edital,
    id_estavel,
    limpar_espacos,
    numero_ano,
    remover_duplicadas,
    sem_acento,
    url_canonica,
)
from coleta.rede import Rede

MAX_PAGINAS = 10
_TITULOS = ("h1", "h2", "h3", "h4", "h5", "h6")
_RE_SUFIXO_EDICAO = re.compile(r"/(?:edit|view)/?$")
_RE_EDITAL = re.compile(r"\s*edital\s+(\d{1,4})/(\d{4})\b", re.IGNORECASE)
_RE_PDF_GOVBR = re.compile(r"/([^/]+)\.pdf(?:/@@[^/]+/file)?/?$", re.IGNORECASE)


def links_da_secao(arvore: LexborHTMLParser, secao: str) -> list[LexborNode]:
    """Links entre o título com o texto `secao` e o título seguinte."""
    alvo = limpar_espacos(secao).casefold()
    dentro = achou = False
    links = []
    for no in arvore.css(", ".join((*_TITULOS, "a[href]"))):
        if no.tag in _TITULOS:
            dentro = limpar_espacos(no.text()).casefold() == alvo
            achou = achou or dentro
        elif dentro:
            links.append(no)
    if not achou:
        raise ErroColeta(f'seção "{secao}" não encontrada na página')
    return links


def _titulo(link: LexborNode) -> str:
    no = link.css_first(".titulo, h2, h3") or link
    return limpar_espacos(no.text(separator=" "))


def titulo_ignorado(titulo: str, ignorar: list[str]) -> bool:
    normal = sem_acento(titulo).lower()
    return any(sem_acento(texto).lower() in normal for texto in ignorar)


def extrair(html: str, fonte: Fonte, url_pagina: str) -> list[tuple[str, str]]:
    """(título, URL) de cada edital da lista."""
    conferir_marcador(html, fonte.marcador_de(url_pagina), url_pagina)
    arvore = ler_html(html)
    opcoes = fonte.opcoes
    links = links_da_secao(arvore, opcoes.secao) if opcoes.secao else arvore.css(opcoes.seletor)
    itens: dict[str, tuple[str, str]] = {}
    for link in links:
        titulo = _titulo(link)
        # links colados por engano com o endereço de edição da página
        url = _RE_SUFIXO_EDICAO.sub("", urljoin(url_pagina, link.attributes.get("href") or ""))
        if link_de_edital(titulo, url) and not titulo_ignorado(titulo, opcoes.ignorar_titulos):
            itens.setdefault(url_canonica(url), (titulo, url))
    return list(itens.values())


def numero_do_edital(titulo: str) -> tuple[int, int] | None:
    """"Edital 32/2026" (sem o "nº") -> (32, 2026)."""
    m = _RE_EDITAL.match(titulo)
    return (int(m.group(1)), int(m.group(2))) if m else None


def _id(fonte: Fonte, titulo: str, url: str) -> str:
    pdf = _RE_PDF_GOVBR.search(url)
    if pdf:  # ".../edital_32.pdf/@@display-file/file": o nome do arquivo identifica
        na = numero_ano(titulo) or numero_do_edital(titulo)
        codigo = f"{na[1]}-{na[0]}" if na else pdf.group(1)
        return id_estavel(fonte.id, codigo=codigo)
    return id_estavel(fonte.id, url=url, titulo=titulo)


def montar(titulo: str, url: str, pagina: PaginaEdital, fonte: Fonte, agora: datetime) -> Edital:
    return criar_edital(
        fonte=fonte,
        agora=agora,
        id=_id(fonte, titulo, url),
        titulo=titulo,
        url=url,
        resumo=pagina.resumo,
        data_abertura=pagina.prazos.abertura,
        etapas=pagina.prazos.etapas,
        prazo=pagina.prazos.prazo,
        publico_alvo=classificar_publico(pagina.publico or ""),
        texto_classificacao=pagina.texto,
        incompleto=pagina.falhou,
    )


def coletar(fonte: Fonte, rede: Rede, agora: datetime) -> list[Edital]:
    itens: dict[str, tuple[str, str]] = {}
    for url_inicial in fonte.urls:
        url: str | None = url_inicial
        vistas: set[str] = set()
        while url and url not in vistas:
            if len(vistas) >= MAX_PAGINAS:
                raise ErroColeta(f"mais de {MAX_PAGINAS} páginas em {url_inicial}")
            vistas.add(url)
            resposta = rede.baixar(url)
            for titulo, link in extrair(resposta.texto, fonte, resposta.url):
                itens.setdefault(url_canonica(link), (titulo, link))
            url = proxima_pagina(resposta.texto, resposta.url)
    editais = []
    for titulo, link in itens.values():
        pagina = abrir_pagina(link, titulo, rede, agora.date()) if fonte.opcoes.abrir_paginas else PaginaEdital()
        editais.append(montar(titulo, link, pagina, fonte, agora))
    editais = remover_duplicadas(editais)
    if fonte.opcoes.exigir_prazo:
        conferir_prazos(editais, fonte.id)
    return editais
