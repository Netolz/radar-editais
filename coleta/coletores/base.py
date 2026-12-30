"""Peças comuns aos coletores."""

from __future__ import annotations

from urllib.parse import parse_qsl, urljoin, urlsplit

from selectolax.lexbor import LexborHTMLParser

from coleta.normalizar import limpar_espacos

LIMITE_RESUMO = 600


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
    if html.lstrip("\ufeff \r\n\t").startswith(("<?xml", "<rss", "{", "[")):
        visivel = limpar_espacos(html).casefold()  # RSS e JSON não têm "texto na tela"
    else:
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
        fechadas = sum(e.incompleto for e in sem_prazo) > len(sem_prazo) / 2
        motivo = "as páginas não abriram" if fechadas else "o layout deve ter mudado"
        raise ErroColeta(f"{fonte_id}: {len(sem_prazo)} de {len(editais)} itens sem prazo; {motivo}")


def cortar_resumo(texto: str | None, limite: int = LIMITE_RESUMO) -> str | None:
    """Resumo curto, terminando numa frase inteira sempre que der."""
    texto = limpar_espacos(texto)
    if len(texto) > limite:
        corte = texto.rfind(". ", 0, limite)
        texto = texto[: corte + 1] if corte > 0 else texto[:limite].rstrip() + "…"
    return texto or None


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
