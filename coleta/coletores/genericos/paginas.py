"""Leitura da página de um edital, comum aos coletores genéricos.

Da página saem só o prazo (sempre por regra, ver prazos.py) e o resumo.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from urllib.parse import urlsplit

from selectolax.lexbor import LexborHTMLParser, LexborNode

from coleta.coletores.base import cortar_resumo, ler_html, texto_visivel
from coleta.coletores.prazos import PrazosAchados, achar_prazos, linhas_visiveis
from coleta.normalizar import limpar_espacos, sem_acento
from coleta.rede import ErroRede, Rede

_SELETORES_CORPO = ("#content-core", "#content", "main article", "article", "main", "#main", "body")
_SELETORES_RESUMO = (".documentDescription", 'meta[name="description"]')
_RE_ARQUIVO = re.compile(r"\.(?:pdf|docx?|xlsx?|zip|odt)(?:/|$)|@@(?:display-file|download)", re.IGNORECASE)


# avisos que os sites colam no alto da página, antes de dizer do que se trata
_RE_AVISO = re.compile(
    r"^\W*(?:informamos|atencao|prezad|em razao d|aviso|comunicado|nota\b|a capes informa|importante|para mais informacoes|saiba mais|acesse)"
)
_RE_TITULO_PUBLICO = re.compile(
    r"\W*(?:publico[- ]alvo|quem pode (?:participar|solicitar|concorrer|se \w+)|d[oae]s? proponentes?|proponentes?"
    r"|elegibilidade)\b"
)
_LIMITE_TEXTO = 2000
_LIMITE_PUBLICO = 500


@dataclass
class PaginaEdital:
    resumo: str | None = None
    texto: str | None = None  # começo do texto corrido, para a classificação
    publico: str | None = None  # trecho "Público-alvo", "Quem pode participar"...
    prazos: PrazosAchados = field(default_factory=PrazosAchados)
    falhou: bool = False  # não abriu, ou veio outra página no lugar


def e_arquivo(url: str) -> bool:
    return bool(_RE_ARQUIVO.search(urlsplit(url).path))


def corpo_da_pagina(arvore: LexborHTMLParser) -> LexborNode | None:
    for seletor in _SELETORES_CORPO:
        no = arvore.css_first(seletor)
        if no is not None and len(limpar_espacos(no.text())) > 80:
            return no
    return arvore.body


def _paragrafos(arvore: LexborHTMLParser, linhas: list[str], titulo: str) -> list[str]:
    """Texto corrido da página: descrição e parágrafos, sem avisos, rótulos e tabelas."""
    descricoes = []
    for seletor in _SELETORES_RESUMO:
        no = arvore.css_first(seletor)
        if no is not None:
            descricoes.append(limpar_espacos(no.attributes.get("content") or no.text()))
    corridas = [linha for linha in linhas if len(linha) >= 80 and " | " not in linha]
    titulo_normal = sem_acento(titulo).lower()
    saida = []
    for texto in [d for d in descricoes if len(d) >= 40] + corridas:
        normal = sem_acento(texto).lower()
        if normal in titulo_normal or titulo_normal in normal[: len(titulo_normal) + 5]:
            if len(normal) < len(titulo_normal) + 40:
                continue  # só repete o título
        if not _RE_AVISO.match(normal) and texto not in saida:
            saida.append(texto)
    return saida


def _trecho_do_publico(linhas: list[str]) -> str | None:
    """O que vem depois de um título como "Público-alvo" ou "Do Proponente"."""
    for i, linha in enumerate(linhas):
        m = _RE_TITULO_PUBLICO.match(sem_acento(linha).lower())
        if m and (len(linha) <= 60 or linha[m.end() : m.end() + 1] == ":"):
            return " ".join([linha[m.end() :], *linhas[i + 1 : i + 5]])[:_LIMITE_PUBLICO]
    return None


def ler_pagina(html: str, titulo: str, hoje: date) -> PaginaEdital:
    arvore = ler_html(html)
    linhas = linhas_visiveis(corpo_da_pagina(arvore))
    paragrafos = _paragrafos(arvore, linhas, titulo)
    return PaginaEdital(
        resumo=cortar_resumo(paragrafos[0]) if paragrafos else None,
        texto=" ".join(paragrafos)[:_LIMITE_TEXTO] or None,
        publico=_trecho_do_publico(linhas),
        prazos=achar_prazos(linhas, hoje),
    )


def abrir_pagina(url: str, titulo: str, rede: Rede, hoje: date) -> PaginaEdital:
    """Arquivo PDF não é aberto: o edital segue sem prazo informado.

    Página fora do ar, ou que não fala do edital (bloqueio, manutenção), volta com
    `falhou`, para o prazo já conhecido não ser apagado.
    """
    if e_arquivo(url):
        return PaginaEdital()
    try:
        html = rede.baixar(url).texto
    except ErroRede:
        return PaginaEdital(falhou=True)
    palavras = set(re.findall(r"[a-z]{4,}", sem_acento(titulo).lower()))
    visivel = sem_acento(texto_visivel(ler_html(html))).lower()
    if sum(p in visivel for p in palavras) < len(palavras) / 2:
        return PaginaEdital(falhou=True)
    return ler_pagina(html, titulo, hoje)
