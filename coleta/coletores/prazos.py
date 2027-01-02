"""Acha o prazo de inscrição ou de envio de propostas no meio do texto de uma página.

Usado pelas fontes que não têm um campo próprio de prazo (BNDES, gov.br, RSS).
Só vale data que está na mesma frase (ou na mesma linha de tabela) de um rótulo
de inscrição ou envio. Data de resultado, de recurso ou de publicação de
documento nunca vira prazo: na dúvida, o edital fica sem prazo informado.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta

from selectolax.lexbor import LexborNode

from coleta.modelos import Etapa
from coleta.normalizar import (
    MESES,
    Prazo,
    encontrar_datas,
    interpretar_prazo,
    limpar_espacos,
    sem_acento,
)

_BLOCOS = {
    "address", "article", "aside", "blockquote", "dd", "div", "dl", "dt", "fieldset", "figure",
    "h1", "h2", "h3", "h4", "h5", "h6", "li", "main", "ol", "p", "pre", "section", "table",
    "tbody", "td", "th", "thead", "tr", "ul",
}  # fmt: skip
_IGNORAR = {"script", "style", "noscript", "template", "nav", "header", "footer", "form", "svg"}
_SEM_NOME = "prazo prorrogado"  # o aviso não diz de qual etapa; recebe o nome da substituída
_LIMITE_LINHA_TABELA = 600
_LIMITE_FRASE = 200
_LIMITE_ROTULO = 120
_LIMITE_TEXTO_PRAZO = 400

_RE_FRASES = re.compile(r"(?<=[.;!?])\s+(?=[A-ZÀ-Ú])")
_RE_ROTULO = re.compile(
    r"\binscric(?:ao|oes)\b|\bsubmiss(?:ao|oes)\b|\bcandidaturas?\b"
    r"|\b(?:envio|apresentacao|recebimento|entrega|encaminhamento) (?:d[aeo]s? )?(?:\w+ ){0,2}(?:pre-)?(?:propostas?|projetos?)\b"
    r"|\bprazo (?:de|para)(?: o)? envio\b"
    r"|\b(?:propostas?|documentacao)\b.{0,40}\b(?:encaminhad|enviad|apresentad|submetid|protocolad)[ao]s?\b"
)
_RE_FORA = re.compile(
    r"\bresultados?\b|\brecursos?\b|\bduvidas?\b|questionament|esclareciment|divulga|\bvigencia\b"
    r"|palestra|contratac|homologa|\brespostas?\b|impugna|cadastramento de instituic|pagamento"
    r"|prestacao de contas|\bmanual\b|\bmodelos?\b|\bportaria\b|\balterac|retifica|\bpublicad[ao]s?\b"
    r"|modificado em|atualizad[ao] em|\bformato,? pdf|\d\s?[km]b\b|\brelacao d|\blista d|avaliac|analise"
    r"|disponibilizac|validacao|\besgotament|\bsuspens"
)
# Prorrogação, reabertura, retificação: o prazo novo é a data depois de "até" ou "para".
_RE_MUDANCA = re.compile(r"\bprorrog|\breabert|\bnov[ao] (?:prazo|data|periodo)\b|\bretifica|\baltera")
_RE_PRAZO_MUDOU = re.compile(r"\bprazo (?:final )?(?:foi )?prorrogado|\bprorroga\w* (?:d?o )?prazo\b|\bnov[ao] (?:prazo|data)\b")
# Num aviso desses, estas palavras não tiram a frase da conta.
_RE_DE_AVISO = re.compile(r"\bpublicad[ao]s?\b|\baltera\w*|\bretifica\w*")
_RE_ABERTURA = re.compile(
    r"\b(?:abertura|inicio) d[aeo]s? (?:\w+ )?"
    r"(?:processo|prazo|periodo|inscric|chamada|submiss|selecao|recebimento|envio|candidatura)"
)
_RE_INTERVALO = re.compile(
    r"\b(?:de|do dia|entre|a partir d[eo](?: dia)?)\b.+\b(?:a|ate|e)\b"
    r"|\d{4}\s*,?\s*(?:a|ate|-|–)\s*(?:o dia )?\d{1,2}[ /.]"  # "16/03/2027 a 09/04/2027"
)
# começo do intervalo sem ano ("de 10 de setembro a 20 de outubro de 2026",
# "08/06 a 26/06/2026", "de 3 a 31 de maio de 2027")
_RE_INICIO_SEM_ANO = re.compile(
    r"(?:\bde|\bdo dia|\bentre|\ba partir de|[:|]|^)\s*(\d{1,2})\s*(?:º|°|o)?"
    r"(?:\s+de\s+([a-z]+)|/(\d{1,2}))?\s*(?:\ba|\bate|\be|-|–)\s"
)
_RE_SO_INICIO = re.compile(r"\ba partir d[eo]\b")
_RE_ATE = re.compile(r"\bate\b")
# Páginas de programa guardam os prazos de edições passadas: valem os que ainda
# vão vencer e os da mesma edição (até 300 dias antes do próximo).
JANELA_DA_EDICAO = timedelta(days=300)


def linhas_visiveis(no: LexborNode | None) -> list[str]:
    """Texto da página em linhas: um parágrafo, item ou linha de tabela por vez."""
    if no is None:
        return []
    partes: list[str] = []

    def visitar(pai: LexborNode) -> None:
        filho = pai.child
        while filho is not None:
            tag = filho.tag or ""
            if tag in ("-text", "#text"):
                partes.append(filho.text(deep=True) or "")
            elif tag == "br":
                partes.append("\n")
            elif tag == "tr" and len(linha := _linha_de_tabela(filho)) <= _LIMITE_LINHA_TABELA:
                partes.append(f"\n{linha}\n")
            elif tag and not tag.startswith(("-", "#", "!")) and tag not in _IGNORAR:
                bloco = tag in _BLOCOS
                if bloco:
                    partes.append("\n")
                visitar(filho)
                if bloco:
                    partes.append("\n")
            filho = filho.next

    visitar(no)
    linhas = (limpar_espacos(linha) for linha in "".join(partes).split("\n"))
    return [linha for linha in linhas if linha]


def _linha_de_tabela(tr: LexborNode) -> str:
    celulas = [limpar_espacos(c.text(separator=" ")) for c in tr.css("td, th")]
    return " | ".join(c for c in celulas if c)


@dataclass
class PrazosAchados:
    abertura: date | None = None
    etapas: list[Etapa] = field(default_factory=list)
    prazo: Prazo = field(default_factory=lambda: Prazo(texto=None, precisao="indefinido"))

    @property
    def achou(self) -> bool:
        return bool(self.etapas or self.prazo.fluxo_continuo or self.prazo.texto)


def _frases(linhas: list[str]) -> list[str]:
    saida: list[str] = []
    for linha in linhas:
        saida.extend(_RE_FRASES.split(linha) if len(linha) > _LIMITE_FRASE else [linha])
    return saida


def _nome_etapa(frase: str) -> str:
    if " | " in frase:  # linha de tabela: a primeira célula é o nome da atividade
        celula = limpar_espacos(re.sub(r"\(\s*https?://[^)]*\)", "", frase.split(" | ")[0]))
        if len(celula) <= 80 and not encontrar_datas(celula):
            return celula.rstrip(" .:")
    normal = sem_acento(frase).lower()
    if "pre-proposta" in normal or "pre proposta" in normal:
        return "Pré-proposta"
    if re.search(r"\binscric", normal):
        return "Inscrições"
    return "Envio de propostas"


def _inicio_sem_ano(normal: str, fim: date) -> date | None:
    m = _RE_INICIO_SEM_ANO.search(normal)
    if not m:
        return None
    mes = fim.month
    if m.group(2):
        mes = MESES.get(m.group(2), 0)
    elif m.group(3):
        mes = int(m.group(3))
    for ano in (fim.year, fim.year - 1):
        try:
            inicio = date(ano, mes, int(m.group(1)))
        except ValueError:
            return None
        if inicio < fim:
            return inicio
    return None


def inicio_do_periodo(texto: str, datas: tuple[date, ...]) -> date | None:
    """Abertura num campo que só traz o período ("29/01 a 30/04/2027"); dois prazos não são período."""
    normal = sem_acento(texto).lower()
    if len(datas) == 1:
        return _inicio_sem_ano(normal, datas[0])
    if len(datas) == 2 and datas[0] < datas[1] and re.search(r"\d{4}\s*(?:a|ate|-|–)\s*\d", normal):
        return datas[0]
    return None


def _novo_prazo(normal: str) -> date | None:
    """A data que passou a valer, numa frase de prorrogação ou reabertura."""
    if not _RE_MUDANCA.search(normal):
        return None
    for m in reversed(list(re.finditer(r"\b(?:ate|para)\b", normal))):
        depois = normal[m.end() :]
        if datas := encontrar_datas(depois):
            # "para inscrição, publicada em 10/01/2027" fala da publicação, não do prazo
            return None if re.search(r"\bpublicad[ao]s? (?:em|no dia)\b", depois) else datas[0]
    return None


def _proxima(datas: list[date], hoje: date) -> date:
    return next((d for d in datas if d >= hoje), datas[-1])


def achar_prazos(linhas: list[str], hoje: date) -> PrazosAchados:
    """Prazos rotulados do texto. Sem rótulo claro, devolve tudo vazio."""
    frases = _frases(linhas)
    etapas: dict[date, Etapa] = {}
    textos: dict[date | None, str] = {}  # texto de onde saiu cada prazo
    inicios: dict[date, date] = {}  # fim do intervalo -> início
    aberturas: list[date] = []  # datas de abertura fora de intervalo
    novos: dict[date, set[date]] = {}  # prazo prorrogado -> outras datas da mesma frase
    comuns: set[date] = set()  # prazos que a página dá fora de um aviso de prorrogação
    fluxo = False

    for i, frase in enumerate(frases):
        normal = sem_acento(frase).lower()
        if _RE_ABERTURA.search(normal) and not _RE_ATE.search(normal):
            datas = encontrar_datas(frase)
            if len(datas) == 1:
                aberturas.append(datas[0])
                continue
        rotulo = _RE_ROTULO.search(normal)
        novo = _novo_prazo(normal)
        if novo and (rotulo or (_RE_PRAZO_MUDOU.search(normal) and "execuc" not in normal)):
            if not _RE_FORA.search(_RE_DE_AVISO.sub(" ", normal)):
                novos[novo] = set(encontrar_datas(frase)) - {novo}
                etapas.setdefault(novo, Etapa(nome=_nome_etapa(frase) if rotulo else _SEM_NOME, data=novo))
                textos.setdefault(novo, frase)
                continue
        if not rotulo or _RE_FORA.search(normal):
            continue
        # Só vale data depois do rótulo: "Em 16/12/2026 saiu a nova versão ... para
        # a submissão de propostas" não é prazo.
        trecho = frase
        depois = frase[rotulo.start() :] if len(normal) == len(frase) else frase
        achado = interpretar_prazo(depois)
        if not (achado.datas or achado.fluxo_continuo) and len(frase) <= _LIMITE_ROTULO:
            # rótulo numa linha e a data na linha seguinte
            seguinte = frases[i + 1] if i + 1 < len(frases) else ""
            normal_seguinte = sem_acento(seguinte).lower()
            if len(seguinte) <= _LIMITE_ROTULO and not _RE_FORA.search(normal_seguinte):
                achado = interpretar_prazo(seguinte)
                trecho = f"{frase.rstrip(' :')}: {seguinte}"
                normal = normal_seguinte
        if not (achado.datas or achado.fluxo_continuo):
            continue
        datas = list(achado.datas)
        if len(datas) >= 2 and datas[0] < datas[-1] and (
            _RE_INTERVALO.search(normal) or _RE_ABERTURA.search(normal)
        ):
            inicios[datas[-1]] = datas[0]
            datas = datas[-1:]
        elif len(datas) == 1:
            if _RE_SO_INICIO.search(normal) and not _RE_ATE.search(normal):
                aberturas.append(datas[0])
                datas = []
            elif inicio := _inicio_sem_ano(normal, datas[0]):
                inicios[datas[0]] = inicio
        fluxo = fluxo or achado.fluxo_continuo
        nome = "Fim do fluxo contínuo" if achado.fluxo_continuo else _nome_etapa(trecho)
        comuns.update(datas)
        for d in datas:
            etapas.setdefault(d, Etapa(nome=nome, data=d))
            textos.setdefault(d, trecho)
        if not datas and achado.fluxo_continuo:
            textos.setdefault(None, trecho)

    # O prazo prorrogado toma o lugar do anterior da mesma etapa.
    for novo in sorted(novos):
        nome = etapas[novo].nome
        antes = [d for d in etapas if d < novo and (nome == _SEM_NOME or etapas[d].nome in (nome, _SEM_NOME))]
        velhos = {d for d in antes if d in novos[novo]}
        if not velhos and novo not in comuns:
            velhos = set(sorted(antes)[-1:])
        for d in velhos:
            nome = etapas[d].nome if nome == _SEM_NOME else nome
            etapas.pop(d)
            if d in inicios:
                inicios.setdefault(novo, inicios[d])
        etapas[novo] = Etapa(nome="Envio de propostas" if nome == _SEM_NOME else nome, data=novo)

    abertura = None
    vigentes: list[date] = []
    if etapas:
        todas = sorted(etapas)
        proxima = _proxima(todas, hoje)
        vigentes = [d for d in todas if d >= proxima - JANELA_DA_EDICAO]
        candidatas = [d for d in aberturas if proxima - JANELA_DA_EDICAO <= d <= proxima]
        abertura = inicios.get(proxima) or max(candidatas, default=None)
    elif aberturas:
        abertura = max(aberturas)
    partes = [textos[d] for d in vigentes if d in textos]
    if None in textos:
        partes.append(textos[None])
    texto = "; ".join(dict.fromkeys(partes)) or None
    if texto and len(texto) > _LIMITE_TEXTO_PRAZO:
        texto = texto[:_LIMITE_TEXTO_PRAZO].rstrip() + "…"
    return PrazosAchados(
        abertura=abertura,
        etapas=[etapas[d] for d in vigentes],
        prazo=Prazo(
            texto=texto,
            precisao="dia" if vigentes else "indefinido",
            fluxo_continuo=fluxo,
            datas=tuple(vigentes),
        ),
    )
