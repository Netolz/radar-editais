"""Coletor da FAPESP: página "Chamadas de Propostas".

Só a seção "Chamadas Abertas (Todas)" é lida: as outras seções de abertas
repetem as mesmas chamadas, e "Chamadas previstas" e "Chamadas passadas" não
são chamadas abertas. Cada chamada é um h3 com link, seguido de linhas como
"Data-limite para submissão de proposta: 11/12/2026", "Área: ..." e
"Modalidade: ...".

Quando a lista mostra só o prazo da pré-proposta, a página da chamada é aberta
para buscar o prazo da proposta completa (as duas viram etapas).
"""

from __future__ import annotations

import re
from datetime import date, datetime
from urllib.parse import urljoin

from selectolax.lexbor import LexborNode

from coleta.coletores.base import (
    ErroColeta,
    conferir_marcador,
    conferir_prazos,
    ler_html,
    link_de_edital,
)
from coleta.coletores.prazos import inicio_do_periodo
from coleta.modelos import Edital, Etapa, Fonte
from coleta.normalizar import (
    Prazo,
    criar_edital,
    id_estavel,
    interpretar_prazo,
    limpar_espacos,
    remover_duplicadas,
    sem_acento,
)
from coleta.rede import ErroRede, Rede

SECAO_ABERTAS = "Abertas (Todas)"
_RE_ROTULO_PRAZO = re.compile(r"prazo|data[s]?[- ]limite|submiss|inscri", re.IGNORECASE)
_RE_ID_NUMERICO = re.compile(r"fapesp\.br/(\d+)(?:/|$)", re.IGNORECASE)
_RE_COMPLEMENTO = re.compile(r"\(([^)]{1,40})\)")
_RE_EXTRAS = re.compile(r"^(Área|Áreas|Modalidade|Modalidades|Programa)$", re.IGNORECASE)
_RE_LINHA_DE_PRAZO = re.compile(r"prazo|limite|submiss|apresenta|envio|entrega")


def _secao_abertas(arvore) -> LexborNode:
    for item in arvore.css("div.accordion__item"):
        cabecalho = item.css_first("div.accordion-header")
        if cabecalho and SECAO_ABERTAS.casefold() in limpar_espacos(cabecalho.text()).casefold():
            return item
    raise ErroColeta(f'seção "{SECAO_ABERTAS}" não encontrada na página da FAPESP')


def _linhas_depois(h3: LexborNode) -> list[str]:
    """Texto entre um h3 e o próximo, quebrado nas linhas (<br>, <p>)."""
    pedacos: list[str] = []
    no = h3.next
    while no is not None:
        if no.tag == "h3" or (no.tag not in ("-text", "#text") and no.css_first("h3")):
            break
        if no.tag in ("br", "p", "hr", "div"):
            pedacos.append("\n")
        pedacos.append(no.text(deep=True) or "")
        no = no.next
    return [limpar_espacos(linha) for linha in "".join(pedacos).split("\n") if limpar_espacos(linha)]


def _nome_etapa(rotulo: str, valor: str) -> str:
    normal = sem_acento(rotulo).lower()
    if "pre-proposta" in normal or "pre proposta" in normal:
        nome = "Pré-proposta"
    elif "proposta completa" in normal or "propostas completas" in normal:
        nome = "Proposta completa"
    else:
        nome = "Submissão de propostas"
    complemento = _RE_COMPLEMENTO.search(valor)
    return f"{nome} ({complemento.group(1).strip()})" if complemento else nome


def _ler_item(linhas: list[str]) -> tuple[str | None, str | None, list[str]]:
    """Separa o rótulo e o valor do prazo e as linhas de área e modalidade."""
    rotulo = valor = None
    extras = []
    for linha in linhas:
        if ":" not in linha:
            continue
        chave, _, resto = linha.partition(":")
        if rotulo is None and _RE_ROTULO_PRAZO.search(chave):
            rotulo, valor = limpar_espacos(chave), limpar_espacos(resto)
        elif _RE_EXTRAS.match(chave.strip()):
            extras.append(f"{chave.strip()}: {limpar_espacos(resto)}")
    if valor is None:
        # linha de prazo sem dois-pontos ("Data-limite 15/03/2027"): a primeira
        # linha com data ou fluxo contínuo que não seja área nem modalidade
        for linha in linhas:
            if _RE_EXTRAS.match(linha.partition(":")[0].strip()):
                continue
            achado = interpretar_prazo(linha)
            if achado.datas or achado.fluxo_continuo:
                valor = linha
                break
    return rotulo, valor, extras


def prazo_proposta_completa(html: str, depois_de: date) -> date | None:
    """Na página da chamada, a data da proposta completa posterior à pré-proposta."""
    arvore = ler_html(html)
    raiz = arvore.css_first("main") or arvore.body
    if raiz is None:
        return None
    for no in raiz.css("script, style"):
        no.decompose()
    linhas = [limpar_espacos(l) for l in raiz.text(separator="\n").split("\n") if limpar_espacos(l)]
    for i, linha in enumerate(linhas):
        normal = sem_acento(linha).lower()
        # só linha de prazo: "Anúncio dos resultados da proposta completa: ..." não vale
        if "proposta completa" not in normal or not _RE_LINHA_DE_PRAZO.search(normal):
            continue
        # a data vem na mesma linha ou logo em seguida (tabela de cronograma)
        for candidata in linhas[i : i + 3]:
            for d in interpretar_prazo(candidata).datas:
                if d > depois_de:
                    return d
    return None


def _id(url: str) -> str:
    m = _RE_ID_NUMERICO.search(url)
    return id_estavel("fapesp", codigo=m.group(1) if m else None, url=url)


def extrair(html: str, fonte: Fonte, agora: datetime, url_pagina: str) -> list[dict]:
    """Lê a lista e devolve os dados brutos de cada chamada aberta."""
    conferir_marcador(html, fonte.marcador, url_pagina)
    secao = _secao_abertas(ler_html(html))
    itens = []
    for h3 in secao.css("h3"):
        link = h3.css_first("a[href]")
        if link is None:
            continue
        url = urljoin(url_pagina, link.attributes.get("href") or "")
        titulo = limpar_espacos(link.text())
        if not link_de_edital(titulo, url):
            continue
        rotulo, valor, extras = _ler_item(_linhas_depois(h3))
        itens.append(
            {
                "titulo": titulo,
                "url": url,
                "rotulo_prazo": rotulo,
                "valor_prazo": valor,
                "resumo": ". ".join(extras) + "." if extras else None,
            }
        )
    return itens


def montar(item: dict, fonte: Fonte, agora: datetime, completa: date | None = None) -> Edital:
    """Transforma os dados brutos de uma chamada em Edital."""
    valor = item["valor_prazo"]
    prazo: Prazo = interpretar_prazo(valor)
    abertura = inicio_do_periodo(valor or "", prazo.datas)
    etapas = []
    if prazo.datas:
        if prazo.fluxo_continuo:
            nome = "Fim do fluxo contínuo"
        else:
            nome = _nome_etapa(item["rotulo_prazo"] or valor or "", valor or "")
        etapas = [Etapa(nome=nome, data=d) for d in prazo.datas if d != abertura]
        if completa:
            etapas.append(Etapa(nome="Proposta completa", data=completa))
    texto_prazo = f"{item['rotulo_prazo']}: {valor}" if item["rotulo_prazo"] and valor else valor
    prazo = Prazo(
        texto=texto_prazo,
        precisao=prazo.precisao,
        fluxo_continuo=prazo.fluxo_continuo,
        datas=prazo.datas,
    )
    return criar_edital(
        fonte=fonte,
        agora=agora,
        id=_id(item["url"]),
        titulo=item["titulo"],
        url=item["url"],
        resumo=item["resumo"],
        data_abertura=abertura,
        etapas=etapas,
        prazo=prazo,
    )


def _so_pre_proposta(item: dict) -> date | None:
    rotulo = sem_acento(item["rotulo_prazo"] or "").lower()
    if "pre-proposta" not in rotulo and "pre proposta" not in rotulo:
        return None
    datas = interpretar_prazo(item["valor_prazo"]).datas
    return datas[-1] if datas else None


def coletar(fonte: Fonte, rede: Rede, agora: datetime) -> list[Edital]:
    editais = []
    for url_lista in fonte.urls:
        resposta = rede.baixar(url_lista)
        for item in extrair(resposta.texto, fonte, agora, resposta.url):
            completa = None
            pre = _so_pre_proposta(item)
            if pre:
                try:
                    pagina = rede.baixar(item["url"])
                    completa = prazo_proposta_completa(pagina.texto, depois_de=pre)
                except ErroRede:
                    completa = None  # fica só a etapa que a lista mostra
            editais.append(montar(item, fonte, agora, completa))
    editais = remover_duplicadas(editais)
    conferir_prazos(editais, fonte.id)
    return editais
