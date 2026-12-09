"""Peças comuns aos coletores."""

from __future__ import annotations

from selectolax.lexbor import LexborHTMLParser

from coleta.normalizar import limpar_espacos


class ErroColeta(Exception):
    """A coleta de uma fonte falhou (página errada, layout mudou, rede)."""


class MarcadorAusente(ErroColeta):
    """O texto que só existe na página certa não apareceu."""


def ler_html(html: str) -> LexborHTMLParser:
    return LexborHTMLParser(html)


def texto_visivel(arvore: LexborHTMLParser) -> str:
    """Texto que a pessoa vê na página: sem scripts, estilos nem comentários."""
    copia = LexborHTMLParser(arvore.html or "")
    for no in copia.css("script, style, noscript, template"):
        no.decompose()
    corpo = copia.body or copia.root
    return limpar_espacos(corpo.text(separator=" ")) if corpo else ""


def tem_marcador(html: str, marcador: str) -> bool:
    visivel = texto_visivel(ler_html(html)).casefold()
    return limpar_espacos(marcador).casefold() in visivel


def conferir_marcador(html: str, marcador: str, url: str) -> None:
    if not tem_marcador(html, marcador):
        raise MarcadorAusente(
            f'marcador "{marcador}" não está em {url} (layout mudou ou página de bloqueio)'
        )
