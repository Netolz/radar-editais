from datetime import date

import pytest

from conftest import ler_fixture, rede_falsa
from coleta.coletores import bndes
from coleta.coletores.base import ErroColeta, MarcadorAusente

DETALHE = (
    "https://www.bndes.gov.br/wps/portal/site/home/mercado-de-capitais/fundos-de-investimentos/"
    "chamadas-publicas-para-fundos/"
)


@pytest.fixture
def paginas(fontes):
    nomes = ("inovacao", "fundos", "socioambiental", "periferias")
    paginas = {u: ler_fixture(f"bndes_{n}_2026-12-30.html") for u, n in zip(fontes["bndes"].urls, nomes)}
    paginas[DETALHE + "fip-conexoes-startups-2026"] = ler_fixture(
        "bndes_fip_conexoes_startups_2026_2026-12-30.html"
    )
    paginas[DETALHE + "fip-ia-2026"] = ler_fixture("bndes_fip_ia_2026_2026-12-30.html")
    return paginas


@pytest.fixture
def editais(fontes, dia30, paginas):
    return {e.id: e for e in bndes.coletar(fontes["bndes"], rede_falsa(paginas), dia30)}


def test_so_as_chamadas_em_andamento(editais):
    ids = sorted(editais)
    assert ids[:5] == [
        "bndes-cpsi-2025-2",
        "bndes-cpsi-2025-3",
        "bndes-cpsi-2026-1",
        "bndes-fip-conexoes-startups-2026",
        "bndes-fip-ia-2026",
    ]
    assert len(ids) == 6 and ids[5].startswith("bndes-fundo-socioambiental-")


def test_link_protegido_do_outlook_vira_o_link_de_verdade(editais):
    assert editais["bndes-cpsi-2026-1"].url == "https://www.worldlabs.org/opportunity/inteligencia-dados-saude"


def test_inovacao_sem_prazo_na_pagina_nao_inventa(editais):
    e = editais["bndes-cpsi-2026-1"]
    assert e.status == "sem prazo informado"
    assert e.tipo_apoio == ["contratação de inovação"]
    assert "saude" in e.temas


def test_fundos_tem_o_prazo_da_pagina_da_chamada(editais):
    a = editais["bndes-fip-conexoes-startups-2026"]
    assert a.url == DETALHE + "fip-conexoes-startups-2026"
    assert (a.data_abertura, a.data_encerramento) == (date(2026, 6, 18), date(2026, 8, 12))
    assert a.publico_alvo == ["fundo de investimento"]
    # "até as 18h do dia 28.05.2026." (ponto final colado na data)
    b = editais["bndes-fip-ia-2026"]
    assert (b.data_abertura, b.data_encerramento) == (date(2026, 4, 9), date(2026, 5, 28))


def test_chamada_permanente_avisa_quando_o_periferias_diz_que_nao_ha(editais, fontes, dia30, paginas):
    e = next(e for i, e in editais.items() if "socioambiental" in i)
    assert e.status == "sem prazo informado"
    assert "não há chamadas abertas" in e.resumo
    url = fontes["bndes"].urls[2]
    paginas[url] = paginas[url].replace("A Chamada Permanente está aberta", "A Chamada Permanente está encerrada")
    ids = [e.id for e in bndes.coletar(fontes["bndes"], rede_falsa(paginas), dia30)]
    assert not [i for i in ids if "socioambiental" in i]


def test_cada_pagina_tem_o_seu_marcador(fontes, dia30, paginas):
    for url in fontes["bndes"].urls:
        com_erro = {**paginas, url: "<html><body>Página em manutenção</body></html>"}
        with pytest.raises(MarcadorAusente):
            bndes.coletar(fontes["bndes"], rede_falsa(com_erro), dia30)


def test_periferias_nao_inventa_chamada_quando_a_frase_muda(fontes, dia30, paginas):
    url = fontes["bndes"].urls[3]
    original = paginas[url]
    assert "não há chamadas abertas" in original

    def coletar(frase):
        paginas[url] = original.replace("não há chamadas abertas", frase)
        return [e for e in bndes.coletar(fontes["bndes"], rede_falsa(paginas), dia30) if e.id == "bndes-periferias"]

    assert coletar("não há editais abertos") == []
    assert coletar("nenhuma chamada está aberta") == []
    assert coletar("consulte o cronograma") == []  # a outra frase ainda diz "Editais abertos: não há"
    original = original.replace("Editais abertos", "Cronograma")
    with pytest.raises(ErroColeta, match="Periferias"):
        coletar("consulte o cronograma")
    [e] = coletar("há uma chamada aberta. Inscrições até 15/02/2027")
    assert (e.data_encerramento, e.status) == (date(2027, 2, 15), "aberto")
