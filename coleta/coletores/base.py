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


def link_de_edital(titulo: str, url: str) -> bool:
    """Item que dá para usar: título de verdade e link http(s).

    Um link de imagem sem texto ou um "javascript:" não é edital e não pode
    derrubar a coleta da fonte inteira.
    """
    return len(titulo) >= 3 and url.lower().startswith(("http://", "https://"))


def conferir_prazos(editais: list, fonte_id: str, minimo: int = 4, fracao: float = 0.5) -> None:
    """Acusa layout mudado mesmo com o marcador presente.

    Se mais da metade dos itens vem sem nenhum texto de prazo, o coletor parou
    de achar a linha do prazo: entregar tudo como "sem prazo informado" seria
    dado errado no site.
    """
    if len(editais) < minimo:
        return
    sem_prazo = [e for e in editais if not e.prazo_texto and not e.etapas and not e.fluxo_continuo]
    if len(sem_prazo) / len(editais) > fracao:
        raise ErroColeta(
            f"{fonte_id}: {len(sem_prazo)} de {len(editais)} itens sem prazo; o layout deve ter mudado"
        )
