"""Coletor da FINEP: a mesma API JSON que a página "Oportunidades" usa.

finep.gov.br/oportunidades monta a lista por JavaScript a partir de
/o/c/chamadapublicas, que responde sem login e sem chave. Detalhes e cuidados
em docs/fontes/finep.md. Os principais:

- Entram as chamadas que o site mostra como abertas (situação diferente de
  "encerrada"). Várias delas já venceram: quem decide o status são as datas.
- prazoProposto vem como "2027-03-25T17:00:00.000Z", mas o "Z" é falso: a página
  mostra 17:00, horário de Brasília. Só a parte da data é usada, sem conversão.
- Sem prazoProposto, o prazo é procurado na descrição.
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime

from coleta.classificar import classificar_temas
from coleta.coletores.base import (
    ErroColeta,
    conferir_marcador,
    cortar_resumo,
    ler_html,
    link_de_edital,
)
from coleta.coletores.prazos import achar_prazos, linhas_visiveis
from coleta.modelos import Edital, Etapa, Fonte
from coleta.normalizar import (
    Prazo,
    criar_edital,
    id_estavel,
    limpar_espacos,
    remover_duplicadas,
    sem_acento,
)
from coleta.rede import Rede

MAX_PAGINAS = 20
PAGINA_CHAMADA = "https://www.finep.gov.br/e/chamada-publica/222684/{id}"
_RE_PRAZO = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:T(\d{2}:\d{2}))?")

PUBLICO = {
    "ict": "ICT",
    "startup": "MPE/startup",
    "cooperativa": "cooperativa",
    "fundos": "fundo de investimento",
    **{f"empresa{n}": "empresa" for n in range(1, 6)},
}
TIPO_APOIO = {"naoReembolsavel": "não reembolsável"}
REGIOES = {
    "norte": ["AC", "AM", "AP", "PA", "RO", "RR", "TO"],
    "nordeste": ["AL", "BA", "CE", "MA", "PB", "PE", "PI", "RN", "SE"],
    "centroOeste": ["DF", "GO", "MS", "MT"],
    "sudeste": ["ES", "MG", "RJ", "SP"],
    "sul": ["PR", "RS", "SC"],
}
TEMAS = {
    "Agro - Bioeconomia e Alimentos": ["agro"],
    "Cidades e Desenvolvimento Urbano": ["infraestrutura"],
    "Educação - Cultura e Sociedade": ["educacao", "cultura"],
    "Energia e Transição Sustentável": ["energia"],
    "Espaço - Defesa e Segurança": ["seguranca"],
    "Inclusão - Tecnologia Social e Assistiva": ["social"],
    "Meio Ambiente - Água e Clima": ["socioambiental"],
    "Mobilidade e Logística": ["infraestrutura"],
    "Saúde e Ciências da Vida": ["saude"],
}
# Chamada marcada com muitas áreas é aberta a qualquer uma: não diz o tema dela.
MAX_AREAS = 4


def _chave(valor: object) -> str:
    return (valor.get("key") or "") if isinstance(valor, dict) else ""


def _areas(item: dict) -> list[str]:
    areas = [c.get("taxonomyCategoryName", "") for c in item.get("taxonomyCategoryBriefs") or []]
    principal = item.get("temaPrincipal")
    if isinstance(principal, dict):
        areas.append(principal.get("name") or "")
    return [a for a in dict.fromkeys(areas) if a in TEMAS]


def _temas(item: dict, fonte: Fonte, titulo: str, descricao: str) -> list[str]:
    areas = _areas(item)
    temas = list(fonte.temas_padrao)
    if areas and len(areas) <= MAX_AREAS:
        temas += [t for a in areas for t in TEMAS[a]] + classificar_temas(titulo)
    else:
        temas += classificar_temas(titulo, descricao)
    return list(dict.fromkeys(temas))


def _prazos(item: dict, linhas: list[str], hoje: date) -> tuple[list[Etapa], Prazo | None, date | None]:
    m = _RE_PRAZO.match(item.get("prazoProposto") or "")
    if m:
        try:
            fim = date.fromisoformat(m.group(1))
        except ValueError as erro:
            raise ErroColeta(f"prazo da FINEP em formato novo: {item.get('prazoProposto')}") from erro
        hora = f", {m.group(2)}" if m.group(2) and m.group(2) != "00:00" else ""
        texto = f"Prazo para envio de propostas até: {fim:%d/%m/%Y}{hora}"
        etapa = Etapa(nome="Envio de propostas", data=fim)
        return [etapa], Prazo(texto=texto, precisao="dia", datas=(fim,)), None
    achados = achar_prazos(linhas, hoje)
    return achados.etapas, achados.prazo, achados.abertura


def montar(item: dict, fonte: Fonte, agora: datetime) -> Edital | None:
    titulo = limpar_espacos(item.get("titulo"))
    id_finep = str(item.get("id") or "")
    url = PAGINA_CHAMADA.format(id=id_finep)
    if not id_finep.isdigit() or not link_de_edital(titulo, url):
        return None
    html = item.get("descricao") or ""
    linhas = linhas_visiveis(ler_html(html).body) if html.strip() else []
    texto = " ".join(linhas) or limpar_espacos(item.get("descricaoRawText"))
    etapas, prazo, abertura = _prazos(item, linhas, agora.date())
    publico = [PUBLICO[k] for p in item.get("publicoAlvo") or [] if (k := _chave(p)) in PUBLICO]
    if publico and "empresa" not in publico and "subvencao economica" in sem_acento(f"{titulo} {texto}").lower():
        publico.append("empresa")  # por lei, a subvenção econômica é para empresas
    resumo = cortar_resumo(texto)
    publicada = _RE_PRAZO.match(item.get("dataDePublicacao") or "")
    if not (etapas or (prazo and prazo.texto)) and publicada:
        # a FINEP mantém como abertas chamadas sem prazo de até 2015: a data avisa
        dia = date.fromisoformat(publicada.group(1))
        resumo = f"Publicada pela FINEP em {dia:%d/%m/%Y}, sem prazo na página. {resumo or ''}"
    apoio = TIPO_APOIO.get(_chave(item.get("tipoDeOportunidade")))
    return criar_edital(
        fonte=fonte,
        agora=agora,
        id=id_estavel(fonte.id, codigo=id_finep),
        titulo=titulo,
        url=url,
        resumo=resumo,
        data_abertura=abertura,
        etapas=etapas,
        prazo=prazo,
        temas=_temas(item, fonte, titulo, texto),
        publico_alvo=list(dict.fromkeys(publico)),
        tipo_apoio=[apoio] if apoio else None,
        abrangencia=REGIOES.get(_chave(item.get("regiao"))),
        texto_classificacao=texto,
    )


def ler_pagina(texto: str, url: str) -> dict:
    try:
        dados = json.loads(texto)
    except ValueError as erro:
        raise ErroColeta(f"a API da FINEP não devolveu JSON em {url}") from erro
    if not isinstance(dados, dict) or not isinstance(dados.get("items"), list):
        raise ErroColeta(f'a API da FINEP veio sem a lista "items" em {url}')
    return dados


def coletar(fonte: Fonte, rede: Rede, agora: datetime) -> list[Edital]:
    itens: dict[str, dict] = {}
    pagina = 1
    while True:
        url = f"{fonte.urls[0]}&page={pagina}"
        resposta = rede.baixar(url)
        conferir_marcador(resposta.texto, fonte.marcador, url)
        dados = ler_pagina(resposta.texto, url)
        itens.update({str(i.get("id")): i for i in dados["items"]})
        if pagina >= int(dados.get("lastPage") or 1):
            break
        pagina += 1
        if pagina > MAX_PAGINAS:
            raise ErroColeta(f"mais de {MAX_PAGINAS} páginas na API da FINEP")
    if len(itens) < int(dados.get("totalCount") or 0):
        raise ErroColeta(f"a API da FINEP anunciou {dados['totalCount']} chamadas e entregou {len(itens)}")
    # A API só manda o campo nas chamadas que têm prazo; nenhuma com ele = campo mudou.
    if not any(i.get("prazoProposto") for i in itens.values()):
        raise ErroColeta('nenhuma chamada da FINEP veio com o campo "prazoProposto"; a API deve ter mudado')
    abertas = [i for i in itens.values() if _chave(i.get("situacao")) != "encerrada"]
    return remover_duplicadas([e for i in abertas if (e := montar(i, fonte, agora))])
