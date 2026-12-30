"""A mesma chamada em mais de uma fonte, e números iguais de séries diferentes."""

import json
from datetime import date, timedelta

import pytest

from coleta.__main__ import executar
from coleta.duplicadas import parecidas
from coleta.modelos import Etapa
from coleta.normalizar import criar_edital, remover_duplicadas
from coleta.rede import Rede

FIP_FINEP = "FIP Conexões Startups – 2026"
FIP_BNDES = "Chamada Pública para Seleção de Fundo de Investimento em Participações – FIP Conexões Startups – 2026"


def edital(fonte, agora, codigo, titulo, url=None, fim=date(2027, 1, 15), orgao=None):
    return criar_edital(
        fonte=fonte,
        agora=agora,
        id=f"{fonte.id}-{codigo}",
        titulo=titulo,
        url=url or f"https://{fonte.id}.gov.br/{codigo}",
        orgao=orgao,
        etapas=[Etapa(nome="Inscrições", data=fim)] if fim else [],
    )


def rodar(pasta, agora, fontes, coletas):
    """coletas: {id da fonte: lista de editais, ou None para simular falha}."""

    def coletor(itens):
        def coletar(*_):
            if itens is None:
                raise RuntimeError("fora do ar")
            return itens

        return coletar

    escolhidas = [fontes[i] for i in coletas]
    executar(escolhidas, Rede(), pasta, agora, {i: coletor(v) for i, v in coletas.items()})
    dados = json.loads((pasta / "editais.json").read_text(encoding="utf-8"))["editais"]
    return {e["id"]: e for e in dados}


# ------------------------------------------------------------ dentro da mesma fonte


def test_mesmo_numero_em_series_diferentes_nao_e_duplicada(fontes, dia30):
    f = fontes["embrapii"]
    titulos = [
        "Chamada Pública Centro de Competência Embrapii nº 01/2026 – Minerais Críticos",
        "Chamada Pública de Unidades Embrapii nº 01/2026 – 3 Institutos Federais",
        "Chamada interna nº 01/2026 para a Jornada do Conhecimento",
    ]
    editais = [edital(f, dia30, str(i), t) for i, t in enumerate(titulos)]
    assert len(remover_duplicadas(editais)) == 3


def test_mesmo_numero_e_titulo_compativel_continua_sendo_duplicada(fontes, dia30):
    f = fontes["cnpq"]
    a = edital(f, dia30, "a", "Chamada CNPq nº 31/2026 - Projeto InspirAÇÃO")
    b = edital(f, dia30, "b", "Chamada Pública CNPq/Petrobras nº 31/2026 - Projeto InspirAÇÃO")
    c = edital(f, dia30, "c", "CHAMADA Nº 31/2026")
    assert [e.id for e in remover_duplicadas([a, b, c])] == ["cnpq-a"]


# ------------------------------------------------------------ entre fontes


def test_mesma_url_vira_um_registro_so(tmp_path, dia30, fontes):
    url = "https://exemplo.gov.br/chamada"
    a = edital(fontes["finep"], dia30, "1", "Chamada de inovação", url)
    b = edital(fontes["fapesc"], dia30, "x", "Chamada nacional de inovação", url + "/")
    dados = rodar(tmp_path, dia30, fontes, {"finep": [a], "fapesc": [b]})
    assert list(dados) == ["finep-1"]
    assert dados["finep-1"]["tambem_divulgado_por"] == [
        {"fonte_id": "fapesc", "nome": "FAPESC", "url": url + "/", "edital_id": None}
    ]


def test_mesmo_numero_e_orgao_em_outra_fonte_vira_um_registro_so(tmp_path, dia30, fontes):
    a = edital(fontes["cnpq"], dia30, "2026-31", "Chamada CNPq nº 31/2026 - Projeto InspirAÇÃO")
    b = edital(fontes["fapesc"], dia30, "x", "Chamada nº 31/2026 Projeto Inspiração", orgao="CNPq")
    outro = edital(fontes["fapesc"], dia30, "y", "Chamada nº 31/2026 Projeto Inspiração")
    dados = rodar(tmp_path, dia30, fontes, {"cnpq": [a], "fapesc": [b, outro]})
    # o de outro órgão (FAPESC) não é fundido
    assert sorted(dados) == ["cnpq-2026-31", "fapesc-y"]


def test_ligacao_fica_quando_a_outra_fonte_falha_e_sai_quando_ela_retira(tmp_path, dia30, fontes):
    url = "https://exemplo.gov.br/chamada"
    a = edital(fontes["finep"], dia30, "1", "Chamada de inovação", url)
    b = edital(fontes["fapesc"], dia30, "x", "Chamada de inovação", url)
    rodar(tmp_path, dia30, fontes, {"finep": [a], "fapesc": [b]})
    dados = rodar(tmp_path, dia30 + timedelta(hours=9), fontes, {"finep": [a], "fapesc": None})
    assert len(dados["finep-1"]["tambem_divulgado_por"]) == 1
    outro = edital(fontes["fapesc"], dia30, "z", "Outro assunto")
    dados = rodar(tmp_path, dia30 + timedelta(hours=18), fontes, {"finep": [a], "fapesc": [outro]})
    assert dados["finep-1"]["tambem_divulgado_por"] == []


def test_quem_ainda_esta_na_outra_fonte_nao_conta_ausencia(tmp_path, dia30, fontes):
    url = "https://exemplo.gov.br/chamada"
    a = edital(fontes["finep"], dia30, "1", "Chamada de inovação", url)
    resto = edital(fontes["finep"], dia30, "2", "Outra chamada")
    b = edital(fontes["fapesc"], dia30, "x", "Chamada de inovação", url)
    rodar(tmp_path, dia30, fontes, {"finep": [a, resto], "fapesc": [b]})
    for i in range(1, 6):
        depois = dia30 + timedelta(hours=9 * i)
        dados = rodar(tmp_path, depois, fontes, {"finep": [resto], "fapesc": [b]})
    assert dados["finep-1"]["coletas_ausente"] == 0
    assert dados["finep-1"]["status"] == "aberto"


def test_registro_ja_publicado_nunca_some(tmp_path, dia30, fontes):
    a = edital(fontes["finep"], dia30, "1", "Chamada de inovação", "https://a.gov.br/1")
    b = edital(fontes["fapesc"], dia30, "x", "Chamada nacional de inovação", "https://b.gov.br/1")
    rodar(tmp_path, dia30, fontes, {"finep": [a], "fapesc": [b]})
    # depois, a FAPESC passa a apontar para a página da FINEP
    b2 = edital(fontes["fapesc"], dia30, "x", "Chamada nacional de inovação", "https://a.gov.br/1")
    dados = rodar(tmp_path, dia30 + timedelta(hours=9), fontes, {"finep": [a], "fapesc": [b2]})
    assert sorted(dados) == ["fapesc-x", "finep-1"]
    assert dados["finep-1"]["tambem_divulgado_por"][0]["edital_id"] == "fapesc-x"
    assert dados["fapesc-x"]["tambem_divulgado_por"][0]["edital_id"] == "finep-1"


def test_parecida_nao_funde_mas_liga_as_duas(tmp_path, dia30, fontes):
    a = edital(fontes["finep"], dia30, "986129", FIP_FINEP, fim=date(2026, 8, 12))
    b = edital(fontes["bndes"], dia30, "fip", FIP_BNDES, fim=date(2026, 8, 12))
    dados = rodar(tmp_path, dia30, fontes, {"finep": [a], "bndes": [b]})
    assert sorted(dados) == ["bndes-fip", "finep-986129"]
    assert dados["finep-986129"]["tambem_divulgado_por"][0]["nome"] == "BNDES"
    assert dados["bndes-fip"]["tambem_divulgado_por"][0]["edital_id"] == "finep-986129"


@pytest.mark.parametrize(
    "a, b, fim_b, esperado",
    [
        (FIP_FINEP, FIP_BNDES, date(2026, 8, 12), True),
        (FIP_FINEP, FIP_BNDES, date(2026, 9, 30), False),  # prazos diferentes: outra chamada
        (FIP_FINEP, FIP_BNDES, None, True),
        (
            "FIP Startup Inteligência Artificial",
            "Seleção de Fundo de Investimento em Participações de Startups de Inteligência Artificial (IA) - 2026",
            date(2026, 8, 12),
            True,
        ),
        ("Programa de Inovação", "Programa de Inovação em Saúde", date(2026, 8, 12), False),  # genérico demais
        ("FIP Nordeste Capital Semente", FIP_BNDES, date(2026, 8, 12), False),
    ],
)
def test_parecidas(fontes, dia30, a, b, fim_b, esperado):
    x = edital(fontes["finep"], dia30, "1", a, fim=date(2026, 8, 12))
    y = edital(fontes["bndes"], dia30, "2", b, fim=fim_b)
    assert parecidas(x, y) is esperado
    assert parecidas(y, x) is esperado
