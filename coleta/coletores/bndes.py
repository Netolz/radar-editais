"""Coletor do BNDES: quatro páginas, cada uma com um formato.

- chamadadeinovacao: título "Chamadas em andamento" e, para cada chamada, um h4
  com o nome, um parágrafo e o link (de fora do BNDES). A página não dá prazo.
- fundos de investimento: lista "Chamadas em andamento"; o prazo de envio está
  na página de cada chamada.
- Fundo Socioambiental: uma frase diz se a "Chamada Permanente está aberta".
- BNDES Periferias: diz se há chamadas abertas.
"""

from __future__ import annotations

import re
from datetime import datetime
from urllib.parse import parse_qs, unquote, urljoin, urlsplit

from selectolax.lexbor import LexborNode

from coleta.coletores.base import (
    ErroColeta,
    conferir_marcador,
    cortar_resumo,
    ler_html,
    link_de_edital,
    texto_visivel,
)
from coleta.coletores.genericos.paginas import abrir_pagina
from coleta.coletores.prazos import achar_prazos, linhas_visiveis
from coleta.modelos import Edital, Fonte
from coleta.normalizar import Prazo, criar_edital, id_estavel, limpar_espacos, remover_duplicadas
from coleta.rede import Rede

SECAO = "chamadas em andamento"
_RE_SEM_CHAMADAS = re.compile(
    r"n[ãa]o h[áa] (?:\w+ ){0,3}?(?:chamadas?|editais|edital|seleç\w+)\b(?: abert[ao]s?)?"
    r"|nenhuma? (?:chamada|edital|seleção)\b(?: \w+){0,3}|(?:chamadas?|editais) abert[ao]s?\s*:\s*n[ãa]o h[áa]",
    re.IGNORECASE,
)
_RE_COM_CHAMADA = re.compile(r"(?:chamadas?|editais|edital|inscriç\w+) (?:\w+ ){0,2}?abert[ao]s?\b", re.IGNORECASE)
_TITULOS = ("h2", "h3", "h4", "h5")
_RE_CPSI = re.compile(r"\bCPSI\s+N\S*\s*(\d{1,4})/(\d{4})", re.IGNORECASE)
_RE_PERMANENTE = re.compile(r"A Chamada Permanente está aberta para ([^.]{10,250})\.", re.IGNORECASE)


def link_real(href: str, base: str) -> str:
    """Desfaz os dois tipos de link indireto do site.

    - "protegido" do Outlook (safelinks), colado por engano: o destino está em url=
    - "?1dmy&urile=wcm:path:/bndes_institucional/home/...": vira o endereço direto
    """
    partes = urlsplit(href)
    consulta = parse_qs(partes.query)
    if (partes.hostname or "").endswith("safelinks.protection.outlook.com") and consulta.get("url"):
        return consulta["url"][0]
    caminho = unquote((consulta.get("urile") or [""])[0])
    if "/bndes_institucional/home/" in caminho:
        destino = caminho.split("/bndes_institucional/home/", 1)[1]
        return urljoin(base, f"/wps/portal/site/home/{destino}")
    return urljoin(base, href)


def _titulo_da_secao(html: str, url: str) -> LexborNode:
    for no in ler_html(html).css(", ".join(_TITULOS)):
        if limpar_espacos(no.text()).casefold() == SECAO:
            return no
    raise ErroColeta(f'título "Chamadas em andamento" não encontrado em {url}')


def _irmaos(no: LexborNode, ate: tuple[str, ...]) -> list[LexborNode]:
    """Elementos depois de `no`, até o próximo título."""
    irmaos = []
    atual = no.next
    while atual is not None and atual.tag not in ate:
        if atual.tag and not atual.tag.startswith(("-", "#", "!")):
            irmaos.append(atual)
        atual = atual.next
    return irmaos


def coletar_inovacao(html: str, url: str, fonte: Fonte, agora: datetime) -> list[Edital]:
    editais = []
    nos = _irmaos(_titulo_da_secao(html, url), ate=("h1", "h2", "h3"))
    for no in nos:
        if no.tag != "h4":
            continue
        titulo = limpar_espacos(no.text())
        textos, destino = [], url
        for irmao in _irmaos(no, ate=("h1", "h2", "h3", "h4")):
            link = irmao.css_first("a[href]")
            if link is not None:
                destino = link_real(link.attributes.get("href") or "", url)
            elif limpar_espacos(irmao.text()):
                textos.append(limpar_espacos(irmao.text()))
        if not link_de_edital(titulo, destino):
            continue
        cpsi = _RE_CPSI.search(titulo)
        codigo = f"cpsi-{cpsi.group(2)}-{int(cpsi.group(1))}" if cpsi else None
        editais.append(
            criar_edital(
                fonte=fonte,
                agora=agora,
                id=id_estavel(fonte.id, codigo=codigo, titulo=titulo),
                titulo=titulo,
                url=destino,
                resumo=cortar_resumo(" ".join(textos)),
                tipo_apoio=["contratação de inovação"],
                publico_alvo=["empresa", "MPE/startup"],
            )
        )
    return editais


def coletar_fundos(html: str, url: str, fonte: Fonte, rede: Rede, agora: datetime) -> list[Edital]:
    editais = []
    for bloco in _irmaos(_titulo_da_secao(html, url), ate=_TITULOS):
        for link in bloco.css("a[href]"):
            titulo = limpar_espacos(link.text())
            destino = link_real(link.attributes.get("href") or "", url)
            if not link_de_edital(titulo, destino):
                continue
            pagina = abrir_pagina(destino, titulo, rede, agora.date())
            editais.append(
                criar_edital(
                    fonte=fonte,
                    agora=agora,
                    id=id_estavel(fonte.id, url=destino),
                    titulo=titulo,
                    url=destino,
                    resumo=pagina.resumo,
                    data_abertura=pagina.prazos.abertura,
                    etapas=pagina.prazos.etapas,
                    prazo=pagina.prazos.prazo,
                    tipo_apoio=["investimento"],
                    publico_alvo=["fundo de investimento"],
                    incompleto=pagina.falhou,
                )
            )
    return editais


def coletar_socioambiental(
    html: str, url: str, fonte: Fonte, agora: datetime, aviso: str | None
) -> list[Edital]:
    m = _RE_PERMANENTE.search(texto_visivel(ler_html(html)))
    if not m:
        return []  # sem a frase, a chamada permanente está fechada
    objeto = limpar_espacos(m.group(1))
    return [
        criar_edital(
            fonte=fonte,
            agora=agora,
            id=id_estavel(fonte.id, codigo=f"fundo-socioambiental-{objeto}"),
            titulo=f"Fundo Socioambiental – {objeto}",
            url=url,
            resumo=" ".join(t for t in ["Chamada permanente do BNDES Fundo Socioambiental.", aviso] if t),
            prazo=Prazo(texto=limpar_espacos(m.group(0)), precisao="indefinido"),
            temas=["social", "socioambiental"],
            publico_alvo=["OSC"],  # "Pessoas jurídicas de direito privado sem fins lucrativos"
            tipo_apoio=["não reembolsável"],
        )
    ]


def coletar_periferias(html: str, url: str, fonte: Fonte, agora: datetime) -> list[Edital]:
    """A página diz se há chamada em duas frases; frase desconhecida é falha, não chamada."""
    arvore = ler_html(html)
    texto = texto_visivel(arvore)
    if not _RE_COM_CHAMADA.search(_RE_SEM_CHAMADAS.sub(" ", texto)):
        if _RE_SEM_CHAMADAS.search(texto):
            return []
        raise ErroColeta(f"BNDES Periferias não diz mais se há chamada aberta: {url}")
    prazos = achar_prazos(linhas_visiveis(arvore.body), agora.date())
    return [
        criar_edital(
            fonte=fonte,
            agora=agora,
            id=id_estavel(fonte.id, codigo="periferias"),
            titulo="BNDES Periferias – chamada de projetos",
            url=url,
            resumo="A página do BNDES Periferias informa que há chamada aberta.",
            data_abertura=prazos.abertura,
            etapas=prazos.etapas,
            prazo=prazos.prazo,
            temas=["social"],
            tipo_apoio=["não reembolsável"],
        )
    ]


def coletar(fonte: Fonte, rede: Rede, agora: datetime) -> list[Edital]:
    paginas: dict[str, tuple[str, str]] = {}
    for url in fonte.urls:
        resposta = rede.baixar(url)
        conferir_marcador(resposta.texto, fonte.marcador_de(url), url)
        # o endereço final é longo e muda a cada acesso: vale o do fontes.yaml
        paginas[url] = (resposta.texto, url)

    periferias = next((h for u, (h, _) in paginas.items() if "periferias" in u), "")
    aviso = None
    if _RE_SEM_CHAMADAS.search(texto_visivel(ler_html(periferias))):
        aviso = (
            "A página do BNDES Periferias informa que não há chamadas abertas no momento: "
            "confirme no Portal do Cliente do BNDES."
        )
    editais: list[Edital] = []
    for url, (html, _) in paginas.items():
        if "chamadadeinovacao" in url:
            editais += coletar_inovacao(html, url, fonte, agora)
        elif "fundos-de-investimentos" in url:
            editais += coletar_fundos(html, url, fonte, rede, agora)
        elif "fundosocioambiental" in url:
            editais += coletar_socioambiental(html, url, fonte, agora, aviso)
        elif "periferias" in url:
            editais += coletar_periferias(html, url, fonte, agora)
        else:
            raise ErroColeta(f"página do BNDES sem leitor: {url}")
    return remover_duplicadas(editais)
