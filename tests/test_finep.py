import json
from datetime import date

import pytest

from conftest import ler_fixture, rede_falsa
from coleta.coletores import finep
from coleta.coletores.base import ErroColeta, MarcadorAusente

LISTA = "https://www.finep.gov.br/o/c/chamadapublicas?sort=dataDePublicacao:desc&pageSize=250&page={}"


@pytest.fixture
def paginas():
    return {LISTA.format(n): ler_fixture(f"finep_api_pagina{n}_2026-12-30.json") for n in (1, 2)}


@pytest.fixture
def editais(fontes, dia30, paginas):
    return {e.id: e for e in finep.coletar(fontes["finep"], rede_falsa(paginas), dia30)}


def test_le_as_duas_paginas_e_deixa_as_encerradas_de_fora(editais):
    assert set(editais) == {
        f"finep-{i}" for i in (1336861, 1075469, 972778, 755727, 754098, 752474)
    }


def test_prazo_e_o_que_a_pagina_mostra_sem_mudar_de_fuso(editais):
    e = editais["finep-1336861"]  # prazoProposto 2027-03-25T17:00:00.000Z
    assert e.data_encerramento == date(2027, 3, 25)
    assert e.prazo_texto == "Prazo para envio de propostas até: 25/03/2027, 17:00"
    assert e.status == "aberto"
    assert e.url == "https://www.finep.gov.br/e/chamada-publica/222684/1336861"
    assert e.publico_alvo == ["cooperativa", "empresa"]
    assert e.tipo_apoio == ["não reembolsável"]
    assert "socioambiental" in e.temas


def test_status_vem_da_data_e_nao_da_situacao_aberta(editais):
    # a FINEP ainda marca como "aberta" uma chamada vencida em 11/05/2026
    assert editais["finep-755727"].status == "encerrado"


def test_sem_prazo_no_campo_procura_na_descricao(editais):
    assert editais["finep-752474"].data_encerramento == date(2025, 5, 22)


def test_sem_prazo_em_lugar_nenhum_nao_inventa(editais):
    e = editais["finep-754098"]
    assert e.data_encerramento is None
    assert e.status == "sem prazo informado"


def test_situacao_vazia_entra_como_no_site(editais):
    assert "finep-1075469" in editais


def test_regiao_da_chamada_vira_abrangencia(editais):
    assert editais["finep-972778"].abrangencia == ["AC", "AM", "AP", "PA", "RO", "RR", "TO"]


def test_lista_incompleta_e_falha(fontes, dia30, paginas):
    dados = json.loads(paginas[LISTA.format(2)])
    dados["items"] = dados["items"][:1]
    paginas[LISTA.format(2)] = json.dumps(dados)
    with pytest.raises(ErroColeta, match="anunciou 7 chamadas e entregou 6"):
        finep.coletar(fontes["finep"], rede_falsa(paginas), dia30)


def test_pagina_de_bloqueio_e_falha(fontes, dia30):
    rede = rede_falsa({LISTA.format(1): "<html><body>Acesso negado</body></html>"})
    with pytest.raises(MarcadorAusente):
        finep.coletar(fontes["finep"], rede, dia30)


def test_chamada_sem_prazo_diz_quando_foi_publicada(editais):
    sem_prazo = [e for e in editais.values() if e.status == "sem prazo informado"]
    assert sem_prazo and all(e.resumo.startswith("Publicada pela FINEP em ") for e in sem_prazo)


def test_aviso_de_publicacao_nao_engole_o_resumo(fontes, dia30):
    item = {
        "id": 1,
        "titulo": "FIP Bioeconomia",
        "dataDePublicacao": "2025-11-11T00:00:00.000Z",
        "descricao": f"<p>Seleção de fundos de {'bioeconomia ' * 60}. Fim.</p>",  # primeira frase longa
    }
    resumo = finep.montar(item, fontes["finep"], dia30).resumo
    assert resumo.startswith("Publicada pela FINEP em 11/11/2025, sem prazo na página. Seleção de fundos")


def test_campo_do_prazo_que_sumiu_da_api_e_falha(fontes, dia30, paginas):
    sem_campo = {u: t.replace('"prazoProposto"', '"prazoNovo"') for u, t in paginas.items()}
    with pytest.raises(ErroColeta, match="prazoProposto"):
        finep.coletar(fontes["finep"], rede_falsa(sem_campo), dia30)


def test_maioria_sem_prazo_nao_e_falha_se_o_campo_existe(fontes, dia30, paginas):
    # chamadas antigas sem prazo ficam na lista; as novas fecham e saem dela
    for url, texto in paginas.items():
        dados = json.loads(texto)
        com_prazo = [i for i in dados["items"] if i.get("prazoProposto")]
        for item in com_prazo[1:]:
            item["situacao"] = {"key": "encerrada"}
        sem_prazo = [i for i in dados["items"] if not i.get("prazoProposto")]
        dados["items"] += [{**i, "id": 900000 + n, "titulo": f"Chamada antiga {n}"} for n, i in enumerate(sem_prazo * 6)]
        paginas[url] = json.dumps(dados)
    assert finep.coletar(fontes["finep"], rede_falsa(paginas), dia30)
