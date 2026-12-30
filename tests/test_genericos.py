from datetime import date

import pytest

from conftest import ler_fixture, rede_falsa
from coleta.coletores import coletor_de
from coleta.coletores.base import ErroColeta, MarcadorAusente, ler_html
from coleta.coletores.genericos import govbr, rss
from coleta.coletores.genericos.paginas import abrir_pagina

CAPES = "https://www.gov.br/capes/pt-br/assuntos/editais-e-resultados-capes"
ACOES = "https://www.gov.br/capes/pt-br/acesso-a-informacao/acoes-e-programas/"
EXTERIOR = ACOES + "bolsas/bolsas-e-auxilios-internacionais/encontre-aqui/paises/"
MINC = "https://www.gov.br/cultura/pt-br/assuntos/editais/inscricoes-abertas"
EMBRAPII = "https://embrapii.org.br/chamadas-publicas/"


# ------------------------------------------------------------ gov.br


@pytest.fixture
def capes(fontes, dia30):
    paginas = {
        CAPES: ler_fixture("capes_lista_2026-12-30.html"),
        EXTERIOR + "multinacional/programa-capes-augm": ler_fixture("capes_augm_2026-12-30.html"),
        EXTERIOR
        + "reino-unido/programa-capes-catedra-chico-mendes-universidade-de-birmingham": ler_fixture(
            "capes_chico_mendes_2026-12-30.html"
        ),
        ACOES
        + "educacao-basica/programas-de-cooperacao-internacional-de-formacao-de-professores-da-educacao-basica"
        "/programa-brasileiro-de-professores-no-cern": ler_fixture("capes_cern_2026-12-30.html"),
        ACOES + "bolsas/bolsas-no-pais/paep": ler_fixture("capes_paep_2026-12-30.html"),
    }
    fonte = fontes["capes"].model_copy(deep=True)
    fonte.opcoes.exigir_prazo = False  # só 4 das páginas estão na fixture
    return {e.id: e for e in govbr.coletar(fonte, rede_falsa(paginas), dia30)}


def test_so_os_links_da_secao(capes):
    assert len(capes) == 37
    assert not [e for e in capes.values() if "resultado" in e.titulo.lower()]


def test_prazo_vem_da_pagina_do_edital(capes):
    paep = capes["capes-paep"]
    assert (paep.data_abertura, paep.data_encerramento) == (date(2026, 9, 10), date(2026, 10, 20))
    assert paep.status == "encerrado"
    augm = capes["capes-programa-capes-augm"]
    assert (augm.data_abertura, augm.data_encerramento) == (date(2027, 2, 1), date(2027, 7, 1))
    assert augm.status == "previsto"


def test_edital_com_varias_chamadas_mostra_a_proxima(capes):
    e = next(e for i, e in capes.items() if "chico-mendes" in i)
    assert [x.data.year for x in e.etapas] == [2027, 2028, 2029]
    assert e.data_encerramento == date(2027, 2, 24)


def test_link_de_edicao_colado_por_engano_vira_a_pagina(capes):
    e = capes["capes-programa-brasileiro-de-professores-no-cern"]
    assert not e.url.endswith("/edit")
    assert e.data_encerramento == date(2027, 1, 11)


def test_pdf_nao_e_aberto_e_o_id_vem_do_numero(capes):
    assert capes["capes-2026-32"].status == "sem prazo informado"
    assert "capes-2026-20" in capes


def test_resumo_pula_os_avisos_da_pagina(capes):
    assert not capes["capes-paep"].resumo.lower().startswith("atenção")


def test_lista_com_cartoes(fontes, dia30):
    lista = ler_fixture("minc_lista_2026-12-30.html")
    link = ler_html(lista).css_first("a.govbr-card-content").attributes["href"]
    paginas = {MINC: lista, link: ler_fixture("minc_edital_2026-12-30.html")}
    editais = govbr.coletar(fontes["minc"], rede_falsa(paginas), dia30)
    assert [e.titulo for e in editais] == ["Edital Biblioteca Comunitária é Cultura Viva"]
    assert editais[0].status == "fluxo contínuo"


def test_secao_que_sumiu_e_falha(fontes, dia30):
    html = "<html><body><main><p>Editais Abertos</p><h2>Outra coisa</h2></main></body></html>"
    with pytest.raises(ErroColeta, match="seção"):
        govbr.coletar(fontes["capes"], rede_falsa({CAPES: html}), dia30)


# ------------------------------------------------------------ RSS


@pytest.fixture
def embrapii(fontes, dia30):
    paginas = {
        EMBRAPII + "feed/": ler_fixture("embrapii_feed_2026-12-30.xml"),
        EMBRAPII + "chamada-publica-centro-de-competencia-embrapii-no-01-2026/": ler_fixture(
            "embrapii_centro_01_2026_2026-12-30.html"
        ),
        EMBRAPII + "chamada-publica-de-unidades-embrapii-no-01-2026/": ler_fixture(
            "embrapii_unidades_01_2026_2026-12-30.html"
        ),
        EMBRAPII
        + "chamada-interna-no-03-para-projetos-de-alto-impacto-em-descarbonizacao-do-setor-de-aco-e-cimento-giz/": (
            ler_fixture("embrapii_interna_03_2026-12-30.html")
        ),
    }
    return {e.id: e for e in rss.coletar(fontes["embrapii"], rede_falsa(paginas), dia30)}


def test_feed_traz_as_recentes_e_nao_funde_numeros_iguais_de_series_diferentes(embrapii):
    # Centro de Competência nº 01/2026 e Unidades nº 01/2026 são chamadas diferentes;
    # a de 2016 ("RESULTADO FINAL") fica de fora
    assert len(embrapii) == 3


def test_etapas_da_tabela_da_pagina(embrapii):
    e = embrapii["embrapii-chamada-publica-centro-de-competencia-embrapii-no-01-2026"]
    assert [x.data for x in e.etapas] == [date(2027, 3, 5), date(2027, 5, 26)]
    assert e.data_abertura == date(2026, 12, 11)
    assert e.publico_alvo == ["ICT"]


def test_data_de_noticia_no_feed_nao_vira_prazo(embrapii):
    # o texto do feed diz "Em 16/12/2026, foi publicada a versão 1.1"
    e = next(e for i, e in embrapii.items() if "interna-no-03" in i)
    assert e.data_encerramento == date(2027, 2, 26)


def test_fluxo_continuo_no_feed_e_no_titulo(fontes, dia30):
    url = fontes["fapesc"].urls[0]
    paginas = {url: ler_fixture("fapesc_feed_2026-12-30.xml")}
    editais = rss.coletar(fontes["fapesc"], rede_falsa(paginas), dia30)
    assert len(editais) == 3
    assert {e.status for e in editais} == {"fluxo contínuo"}
    assert sorted(str(e.data_encerramento) for e in editais) == ["2028-06-30", "2028-06-30", "None"]
    assert all(e.abrangencia == ["SC"] for e in editais)


def test_feed_valido_sem_itens_e_lista_vazia(fontes, dia30):
    f = fontes["fapesc"]
    vazio = '<?xml version="1.0"?><rss version="2.0"><channel><title>Chamadas Abertas</title></channel></rss>'
    assert rss.coletar(f, rede_falsa({f.urls[0]: vazio}), dia30) == []


@pytest.mark.parametrize(
    "texto, erro",
    [
        ("<html><body>Manutenção</body></html>", MarcadorAusente),
        ("<rss><channel><title>Chamadas Abertas</title><item></channel></rss>", ErroColeta),
        ('<!DOCTYPE x [<!ENTITY a "b">]><rss><channel><title>Chamadas Abertas</title></channel></rss>', ErroColeta),
    ],
)
def test_feed_estragado_e_falha(fontes, dia30, texto, erro):
    f = fontes["fapesc"]
    with pytest.raises(erro):
        rss.coletar(f, rede_falsa({f.urls[0]: texto}), dia30)


def test_coletor_generico_e_escolhido_pelo_tipo(fontes):
    assert coletor_de(fontes["embrapii"]) is rss.coletar
    assert coletor_de(fontes["capes"]) is govbr.coletar
    sem_marcador = fontes["capes"].model_copy(update={"marcador": "A_DEFINIR"})
    assert coletor_de(sem_marcador) is None


# ------------------------------------------------------------ páginas que não abrem e feeds longos


def test_pagina_fora_do_ar_ou_de_bloqueio_marca_o_edital_como_incompleto(dia30):
    url = "https://www.gov.br/x/bolsas-mobilidade"
    titulo = "Bolsas de Mobilidade Acadêmica"
    boa = f"<main><h1>{titulo}</h1><p>Inscrições até 15/02/2027. {'Texto do edital. ' * 9}</p></main>"
    bloqueio = "<main><h1>Verificação de segurança</h1><p>Confirme que você não é um robô para continuar.</p></main>"
    assert not abrir_pagina(url, titulo, rede_falsa({url: boa}), dia30.date()).falhou
    assert abrir_pagina(url, titulo, rede_falsa({url: bloqueio}), dia30.date()).falhou
    assert abrir_pagina(url, titulo, rede_falsa({}), dia30.date()).falhou
    assert not abrir_pagina(url + ".pdf", titulo, rede_falsa({}), dia30.date()).falhou


def test_edital_da_capes_com_pagina_fora_do_ar_sai_incompleto(capes):
    assert not capes["capes-paep"].incompleto
    assert capes["capes-cofecub"].incompleto  # 404 na fixture


def test_falha_diz_se_as_paginas_nao_abriram(fontes, dia30):
    paginas = {CAPES: ler_fixture("capes_lista_2026-12-30.html")}
    with pytest.raises(ErroColeta, match="37 de 37 itens sem prazo; as páginas não abriram"):
        govbr.coletar(fontes["capes"], rede_falsa(paginas), dia30)


def _feed(numeros):
    itens = "".join(
        f"<item><title>Edital de pesquisa {n}</title><link>https://fapesc.sc.gov.br/edital-{n}/</link>"
        "<pubDate>Mon, 28 Dec 2026 12:00:00 +0000</pubDate>"
        f"<description>Inscrições do edital de pesquisa {n} até 15/02/2027.</description></item>"
        for n in numeros
    )
    return f"<rss><channel><title>Chamadas Abertas</title>{itens}</channel></rss>"


def test_feed_do_wordpress_com_mais_de_dez_itens_segue_as_paginas(fontes, dia30):
    # sem isso, o 11º edital mais novo seria dado como "retirado da fonte"
    fonte = fontes["fapesc"]
    url = fonte.urls[0]
    paginas = {url: _feed(range(1, 11)), f"{url}?paged=2": _feed(range(11, 14))}
    pedidos = []
    assert len(rss.coletar(fonte, rede_falsa(paginas, pedidos), dia30)) == 13
    assert pedidos == [url, f"{url}?paged=2"]


def test_feed_com_dez_itens_exatos_ou_que_ignora_a_pagina_termina(fontes, dia30):
    fonte = fontes["fapesc"]
    url = fonte.urls[0]
    dez = _feed(range(1, 11))
    assert len(rss.coletar(fonte, rede_falsa({url: dez}), dia30)) == 10  # página 2 responde 404
    assert len(rss.coletar(fonte, rede_falsa({url: dez, f"{url}?paged=2": dez}), dia30)) == 10
