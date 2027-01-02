from datetime import date

import pytest

from conftest import ler_fixture, rede_falsa
from coleta.coletores import cnpq, fapesp
from coleta.coletores.base import MarcadorAusente

CNPQ_URL = "https://www.gov.br/cnpq/pt-br/chamadas/abertas-para-submissao"
FAPESP_URL = "https://fapesp.br/chamadas"
FAPESP_18515 = "https://fapesp.br/18515"
FAPESP_18515_FINAL = "https://fapesp.br/18515/chamada-de-propostas-para-o-programa-pipe-jornada-tecnologica-2a-rodada-2026-fase-1"


# ------------------------------------------------------------ CNPq


@pytest.fixture
def editais_cnpq(fontes, agora):
    rede = rede_falsa({CNPQ_URL: ler_fixture("cnpq_abertas_2026-12-09.html")})
    return {e.id: e for e in cnpq.coletar(fontes["cnpq"], rede, agora)}


def test_cnpq_traz_as_11_chamadas_sem_duplicadas(editais_cnpq):
    assert len(editais_cnpq) == 11
    assert len({e.url for e in editais_cnpq.values()}) == 11


def test_cnpq_campos_de_uma_chamada(editais_cnpq):
    e = editais_cnpq["cnpq-2026-31"]
    assert e.titulo == "Chamada Pública CNPq/Petrobras nº 31/2026 - Projeto InspirAÇÃO"
    assert e.url.endswith("/chamada-no-31-2026/chamada-publica-cnpq-N-31-2026")
    assert e.data_abertura == date(2026, 10, 26)
    assert e.data_encerramento == date(2027, 1, 15)
    assert e.prazo_precisao == "dia"
    assert e.status == "aberto"
    assert e.orgao == "CNPq"
    assert e.abrangencia == ["nacional"]
    assert e.resumo.startswith("O Conselho Nacional de Desenvolvimento")
    assert "Retificação 01" in [d.titulo for d in e.documentos]


def test_cnpq_status_vem_das_datas_e_nao_da_pagina(editais_cnpq):
    # está em "Abertas para Submissão", mas as inscrições terminaram em 04/12/2026
    assert editais_cnpq["cnpq-2026-34"].status == "encerrado"
    assert editais_cnpq["cnpq-2026-30"].status == "encerrando"  # termina em 11/12/2026


def test_cnpq_nao_segue_o_proximo_que_leva_para_outra_secao(fontes, agora):
    pedidos: list[str] = []
    rede = rede_falsa({CNPQ_URL: ler_fixture("cnpq_abertas_2026-12-09.html")}, pedidos)
    cnpq.coletar(fontes["cnpq"], rede, agora)
    assert pedidos == [CNPQ_URL]


def test_cnpq_sem_marcador_e_falha(fontes, agora):
    rede = rede_falsa({CNPQ_URL: "<html><body><h1>Acesso negado</h1></body></html>"})
    with pytest.raises(MarcadorAusente):
        cnpq.coletar(fontes["cnpq"], rede, agora)


def test_cnpq_marcador_com_zero_itens_e_lista_vazia(fontes, agora):
    html = "<html><body><h1>Abertas para Submissão</h1><p>Nenhuma chamada.</p></body></html>"
    assert cnpq.coletar(fontes["cnpq"], rede_falsa({CNPQ_URL: html}), agora) == []


# ------------------------------------------------------------ FAPESP


@pytest.fixture
def paginas_fapesp():
    return {
        FAPESP_URL: ler_fixture("fapesp_chamadas_2026-12-09.html"),
        FAPESP_18515: f"<meta http-equiv=\"refresh\" content=\"0; URL='{FAPESP_18515_FINAL}'\"/>",
        FAPESP_18515_FINAL: ler_fixture("fapesp_chamada_18515_2026-12-09.html"),
    }


@pytest.fixture
def editais_fapesp(fontes, agora, paginas_fapesp):
    return {e.id: e for e in fapesp.coletar(fontes["fapesp"], rede_falsa(paginas_fapesp), agora)}


def test_fapesp_traz_as_20_abertas_sem_duplicadas(editais_fapesp):
    assert len(editais_fapesp) == 20
    assert len({e.url for e in editais_fapesp.values()}) == 20


def test_fapesp_le_so_a_secao_de_abertas(editais_fapesp):
    # "Chamadas passadas" lista páginas de anos anteriores (fapesp.br/2185 etc.)
    assert "fapesp-2185" not in editais_fapesp


def test_fapesp_etapas_pre_proposta_e_proposta_completa(editais_fapesp):
    e = editais_fapesp["fapesp-18515"]
    assert [(x.nome, x.data) for x in e.etapas] == [
        ("Pré-proposta", date(2027, 1, 26)),
        ("Proposta completa", date(2027, 3, 29)),
    ]
    assert e.data_encerramento == date(2027, 1, 26)  # a próxima etapa


def test_fapesp_sem_pagina_da_chamada_fica_so_a_pre_proposta(fontes, agora, paginas_fapesp):
    del paginas_fapesp[FAPESP_18515_FINAL]
    editais = {e.id: e for e in fapesp.coletar(fontes["fapesp"], rede_falsa(paginas_fapesp), agora)}
    assert [x.nome for x in editais["fapesp-18515"].etapas] == ["Pré-proposta"]


def test_fapesp_prazo_vago_nao_vira_dia(editais_fapesp):
    e = editais_fapesp["fapesp-18378"]
    assert e.data_encerramento is None
    assert e.prazo_precisao == "mes"
    assert e.status == "sem prazo informado"
    assert "fim de março de 2027" in e.prazo_texto


def test_fapesp_fluxo_continuo(editais_fapesp):
    continuos = [e for e in editais_fapesp.values() if e.fluxo_continuo]
    assert len(continuos) == 5
    assert all(e.status == "fluxo contínuo" for e in continuos)
    assert "fapesp-acordos-dfg" in editais_fapesp


def test_fapesp_campos(editais_fapesp):
    e = editais_fapesp["fapesp-18407"]
    assert e.titulo == "SPRINT 2026"
    assert e.etapas[0].nome == "Submissão de propostas (Edição 2)"
    assert e.data_encerramento == date(2027, 2, 22)
    assert e.abrangencia == ["SP"]
    assert e.resumo == "Áreas: todas. Modalidade: mobilidade de pesquisadores."
    # URL antiga com www e http vira o mesmo id
    assert editais_fapesp["fapesp-11999"].url == "http://www.fapesp.br/11999"


def test_fapesp_marcador_so_em_comentario_e_falha(fontes, agora):
    html = "<html><body><!-- Chamadas Abertas (Todas) --><h1>Chamadas</h1></body></html>"
    with pytest.raises(MarcadorAusente):
        fapesp.coletar(fontes["fapesp"], rede_falsa({FAPESP_URL: html}), agora)


# ------------------------------------------------------------ red test da fase 1

from coleta.coletores.base import ErroColeta  # noqa: E402

LISTA_FAPESP = (
    '<main><div class="accordion__item"><div class="accordion-header">Chamadas Abertas (Todas)</div>'
    "<div>{}</div></div></main>"
)


def item_cnpq(n, inscricoes="Inscrições: 01/11/2026 a 15/03/2027", extra=""):
    return (
        f'<div class="item"><h2 class="headline"><a href="https://www.gov.br/cnpq/c/chamada-no-{n}-2026/x">'
        f"Chamada CNPq nº {n}/2026</a></h2><div id=\"parent-fieldname-text\"><ul><li>{inscricoes}</li>{extra}</ul></div></div>"
    )


def test_item_sem_titulo_ou_link_estranho_nao_derruba_a_fonte(fontes, agora):
    html = LISTA_FAPESP.format(
        '<h3><a href="https://fapesp.br/9"><img src="x.png"></a></h3>Prazo: 10/03/2027<br>'
        '<h3><a href="javascript:void(0)">Chamada estranha</a></h3>Prazo: 10/03/2027<br>'
        '<h3><a href="https://fapesp.br/1">Chamada boa</a></h3>Prazo: 15/03/2027<br>'
    )
    editais = fapesp.coletar(fontes["fapesp"], rede_falsa({FAPESP_URL: html}), agora)
    assert [e.id for e in editais] == ["fapesp-1"]


def test_fapesp_linha_de_prazo_sem_dois_pontos(fontes, agora):
    html = LISTA_FAPESP.format('<h3><a href="https://fapesp.br/1">Chamada boa</a></h3>Data-limite 15/03/2027<br>Área: todas<br>')
    e = fapesp.coletar(fontes["fapesp"], rede_falsa({FAPESP_URL: html}), agora)[0]
    assert e.data_encerramento == date(2027, 3, 15)
    assert e.status == "aberto"


def test_fapesp_fluxo_continuo_com_fim(fontes, agora):
    html = LISTA_FAPESP.format('<h3><a href="https://fapesp.br/1">Chamada X</a></h3>Submissão: fluxo contínuo até 30/06/2027<br>')
    e = fapesp.coletar(fontes["fapesp"], rede_falsa({FAPESP_URL: html}), agora)[0]
    assert e.fluxo_continuo and e.status == "fluxo contínuo"
    assert [(x.nome, x.data) for x in e.etapas] == [("Fim do fluxo contínuo", date(2027, 6, 30))]


def test_fapesp_resultado_da_proposta_completa_nao_vira_prazo():
    html = (
        "<main><p>Data limite para submissão da pré-proposta: 26/01/2027</p>"
        "<p>Divulgação do resultado da proposta completa: 30/06/2027</p>"
        "<p>Prazo para apresentação da proposta completa: 29/03/2027</p></main>"
    )
    assert fapesp.prazo_proposta_completa(html, depois_de=date(2027, 1, 26)) == date(2027, 3, 29)


def test_layout_mudado_com_marcador_presente_e_falha(fontes, agora):
    # o marcador continua, mas a linha do prazo sumiu de todos os itens
    itens = "".join(f'<h3><a href="https://fapesp.br/{n}">Chamada {n}</a></h3><div>Área: todas</div>' for n in range(1, 6))
    with pytest.raises(ErroColeta, match="sem prazo"):
        fapesp.coletar(fontes["fapesp"], rede_falsa({FAPESP_URL: LISTA_FAPESP.format(itens)}), agora)


def test_cnpq_prorrogacao_em_linha_separada(fontes, agora):
    html = "<h1>Abertas para Submissão</h1>" + item_cnpq(
        5, "Inscrições: 01/11/2026 a 15/12/2026", "<li>Prorrogação das inscrições até 30/01/2027</li>"
    )
    e = cnpq.coletar(fontes["cnpq"], rede_falsa({CNPQ_URL: html}), agora)[0]
    assert e.data_abertura == date(2026, 11, 1)
    assert e.data_encerramento == date(2027, 1, 30)
    assert "Prorrogação" in e.prazo_texto


def test_cnpq_segue_paginacao_mesmo_com_link_so_numerico(fontes, agora):
    pagina2 = CNPQ_URL + "?b_start:int=20"
    p1 = (
        "<h1>Abertas para Submissão</h1>" + item_cnpq(1) + item_cnpq(2)
        + f'<nav class="pagination"><a href="{pagina2}">2</a><a href="{pagina2}">»</a></nav>'
        + '<a class="next" href="https://www.gov.br/cnpq/pt-br/chamadas/Busca_abertas">Próximo »</a>'
    )
    p2 = (
        "<h1>Abertas para Submissão</h1>" + item_cnpq(3)
        + f'<nav class="pagination"><a href="{CNPQ_URL}?b_start:int=0">1</a></nav>'
    )
    pedidos: list[str] = []
    editais = cnpq.coletar(fontes["cnpq"], rede_falsa({CNPQ_URL: p1, pagina2: p2}, pedidos), agora)
    assert sorted(e.id for e in editais) == ["cnpq-2026-1", "cnpq-2026-2", "cnpq-2026-3"]
    assert pedidos == [CNPQ_URL, pagina2]


@pytest.mark.parametrize(
    "valor, abertura, prazos",
    [
        # caso real: CEPID, com inscrições só a partir de 29/01, aparecia como aberto em 02/01
        ("29/01 a 30/04/2027", date(2027, 1, 29), [date(2027, 4, 30)]),
        ("15/12 a 20/01/2027", date(2026, 12, 15), [date(2027, 1, 20)]),
        ("29/01/2027 a 30/04/2027", date(2027, 1, 29), [date(2027, 4, 30)]),
        ("30/04/2027", None, [date(2027, 4, 30)]),
        # dois ciclos são dois prazos, não um período
        ("30/01/2027 (Ciclo 1) e 26/02/2027 (Ciclo 2)", None, [date(2027, 1, 30), date(2027, 2, 26)]),
    ],
)
def test_fapesp_periodo_de_submissao_tem_dia_de_abertura(fontes, agora, valor, abertura, prazos):
    item = {
        "titulo": "Chamada CEPID",
        "url": "https://fapesp.br/18565/chamada-cepid",
        "rotulo_prazo": "Período de submissão de pré-propostas (SAGe)",
        "valor_prazo": valor,
        "resumo": None,
    }
    e = fapesp.montar(item, fontes["fapesp"], agora)
    assert e.data_abertura == abertura
    assert [x.data for x in e.etapas] == prazos
    if abertura and abertura > agora.date():
        assert e.status == "previsto"
