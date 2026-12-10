from datetime import date, datetime, timedelta

import pytest

from coleta.modelos import Etapa
from coleta.normalizar import (
    FUSO,
    LIMITE_AUSENCIAS,
    calcular_status,
    criar_edital,
    encontrar_datas,
    escolher_encerramento,
    id_estavel,
    interpretar_prazo,
    mesclar,
    numero_ano,
    parse_data_br,
    remover_duplicadas,
    url_canonica,
)

HOJE = date(2026, 12, 9)


# ------------------------------------------------------------ datas


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("15/01/2027", date(2027, 1, 15)),
        ("Inscrições: 1/3/2027", date(2027, 3, 1)),
        ("prazo 15/01/27", date(2027, 1, 15)),
        ("prazo 15.01.2027", date(2027, 1, 15)),
        ("versão 1.2.26 do edital", None),  # número de versão não é data
        ("R$ 1.500.000,00", None),
        ("15 de maio de 2026", date(2026, 5, 15)),
        ("1º de março de 2027", date(2027, 3, 1)),
        ("01 de Março de 2027", date(2027, 3, 1)),
        ("até 31/02/2027", None),  # data impossível não vira data
        ("sem data", None),
    ],
)
def test_parse_data_br(texto, esperado):
    assert parse_data_br(texto) == esperado


def test_encontrar_datas_na_ordem():
    assert encontrar_datas("26/10/2026 a 15/01/2027") == [date(2026, 10, 26), date(2027, 1, 15)]


def test_prazo_dia():
    prazo = interpretar_prazo("Data-limite: 22/02/2027 (Edição 2)")
    assert prazo.precisao == "dia"
    assert prazo.datas == (date(2027, 2, 22),)
    assert not prazo.fluxo_continuo


@pytest.mark.parametrize(
    "texto",
    ["final de março de 2027", "fim de março de 2027", "Junho de 2027", "março/2027", "até 03/2027"],
)
def test_prazo_vago_fica_no_mes_sem_inventar_dia(texto):
    prazo = interpretar_prazo(texto)
    assert prazo.precisao == "mes"
    assert prazo.datas == ()
    assert prazo.texto == texto


@pytest.mark.parametrize("texto", ["fluxo contínuo", "Submissão: FLUXO CONTINUO"])
def test_fluxo_continuo(texto):
    prazo = interpretar_prazo(texto)
    assert prazo.fluxo_continuo
    assert prazo.precisao == "indefinido"


def test_fluxo_continuo_com_data_final_tem_fim(fontes, agora):
    prazo = interpretar_prazo("Submissão em fluxo contínuo até 30/06/2027")
    assert prazo.fluxo_continuo
    assert prazo.datas == (date(2027, 6, 30),)
    e = criar_edital(
        fonte=fontes["fapesp"], agora=agora, id="fapesp-1", titulo="Chamada X", url="https://fapesp.br/1",
        etapas=[Etapa(nome="Fim do fluxo contínuo", data=date(2027, 6, 30))], prazo=prazo,
    )
    assert e.status == "fluxo contínuo"
    depois = datetime(2027, 7, 1, 9, 0, tzinfo=FUSO)
    assert mesclar([e], {}, depois)[0].status == "encerrado"  # o fluxo acabou


@pytest.mark.parametrize("texto", ["indeterminado", "consulte a chamada", None, "  "])
def test_prazo_indefinido(texto):
    prazo = interpretar_prazo(texto)
    assert prazo.precisao == "indefinido"
    assert prazo.datas == ()
    assert not prazo.fluxo_continuo


# ------------------------------------------------------------ etapas e status


def etapas(*datas):
    return [Etapa(nome=f"etapa {i}", data=d) for i, d in enumerate(datas)]


def test_encerramento_e_a_proxima_etapa():
    lista = etapas(date(2027, 1, 26), date(2027, 3, 29))
    assert escolher_encerramento(lista, HOJE) == date(2027, 1, 26)
    assert escolher_encerramento(lista, date(2027, 2, 1)) == date(2027, 3, 29)


def test_depois_da_ultima_etapa_fica_a_data_dela():
    lista = etapas(date(2027, 1, 26), date(2027, 3, 29))
    assert escolher_encerramento(lista, date(2027, 5, 1)) == date(2027, 3, 29)


def status(**kw):
    base = dict(data_encerramento=None, data_abertura=None, fluxo_continuo=False, coletas_ausente=0, hoje=HOJE)
    base.update(kw)
    return calcular_status(**base)


def test_status():
    assert status(data_encerramento=HOJE + timedelta(days=30)) == "aberto"
    assert status(data_encerramento=HOJE + timedelta(days=7)) == "encerrando"
    assert status(data_encerramento=HOJE) == "encerrando"  # o dia do prazo ainda vale
    assert status(data_encerramento=HOJE - timedelta(days=1)) == "encerrado"
    assert status(fluxo_continuo=True) == "fluxo contínuo"
    assert status() == "sem prazo informado"
    assert status(data_abertura=HOJE + timedelta(days=3), data_encerramento=HOJE + timedelta(days=40)) == "previsto"
    assert status(data_encerramento=HOJE + timedelta(days=30), coletas_ausente=LIMITE_AUSENCIAS) == "retirado da fonte"
    # prazo vencido continua "encerrado" mesmo ausente da fonte
    assert status(data_encerramento=HOJE - timedelta(days=1), coletas_ausente=9) == "encerrado"


# ------------------------------------------------------------ ids e duplicadas


def test_url_canonica():
    assert url_canonica("http://www.fapesp.br/11999/") == "https://fapesp.br/11999"
    assert url_canonica("https://fapesp.br/11999?utm_source=x") == "https://fapesp.br/11999"


def test_id_estavel():
    assert id_estavel("cnpq", codigo="2026-31") == "cnpq-2026-31"
    assert id_estavel("fapesp", url="https://fapesp.br/acordos-dfg") == "fapesp-acordos-dfg"
    assert id_estavel("fonte_x", titulo="Edital Nº 5 – Inovação") == "fonte-x-edital-no-5-inovacao"


def novo(fonte, agora, id="cnpq-2026-1", url="https://exemplo.gov.br/c1", titulo="Chamada nº 1/2026", fim=date(2027, 1, 15), **kw):
    return criar_edital(
        fonte=fonte, agora=agora, id=id, titulo=titulo, url=url, etapas=[Etapa(nome="Inscrições", data=fim)], **kw
    )


@pytest.mark.parametrize(
    "titulo, esperado",
    [
        ("Chamada CNPq nº 31/2026", (31, 2026)),
        ("CHAMADA CNPq N° 38/2026 - CIÊNCIA", (38, 2026)),
        ("Edital n.º 2/2027", (2, 2027)),
        ("Call No. 7/2026", (7, 2026)),
        ("Chamada Horizon Region 1/2027", None),  # "n" no fim de palavra não é número
        ("Programa Jovem Pesquisador 3/2026", None),
    ],
)
def test_numero_ano(titulo, esperado):
    assert numero_ano(titulo) == esperado


def test_duplicadas_por_url_e_por_numero(fontes, agora):
    f = fontes["cnpq"]
    a = novo(f, agora)
    b = novo(f, agora, id="cnpq-outro", url="http://www.exemplo.gov.br/c1/")
    c = novo(f, agora, id="cnpq-terceiro", url="https://exemplo.gov.br/c3", titulo="CHAMADA Nº 01/2026 retificada")
    d = novo(f, agora, id="cnpq-2026-2", url="https://exemplo.gov.br/c2", titulo="Chamada nº 2/2026")
    assert [e.id for e in remover_duplicadas([a, b, c, d])] == ["cnpq-2026-1", "cnpq-2026-2"]


# ------------------------------------------------------------ mesclar com o arquivo anterior


def test_mesclar_conta_ausencias_e_marca_retirado(fontes, agora):
    f = fontes["cnpq"]
    edital = novo(f, agora)
    dados = mesclar([], {"cnpq": [edital]}, agora)
    for i in range(LIMITE_AUSENCIAS):
        depois = agora + timedelta(hours=12 * (i + 1))
        dados = mesclar(dados, {"cnpq": []}, depois)
    assert dados[0].coletas_ausente == LIMITE_AUSENCIAS
    assert dados[0].status == "retirado da fonte"


def test_fonte_que_falhou_nao_conta_ausencia(fontes, agora):
    f = fontes["cnpq"]
    dados = mesclar([], {"cnpq": [novo(f, agora)]}, agora)
    dados = mesclar(dados, {}, agora + timedelta(hours=12))  # cnpq falhou
    assert dados[0].coletas_ausente == 0
    assert dados[0].status == "aberto"


def test_nada_se_apaga(fontes, agora):
    f = fontes["cnpq"]
    dados = mesclar([], {"cnpq": [novo(f, agora)]}, agora)
    dados = mesclar(dados, {"fapesp": []}, agora)
    assert len(dados) == 1


def test_retificacao_atualiza_data(fontes, agora):
    f = fontes["cnpq"]
    dados = mesclar([], {"cnpq": [novo(f, agora)]}, agora)
    depois = agora + timedelta(days=1)
    igual = mesclar(dados, {"cnpq": [novo(f, depois)]}, depois)[0]
    assert igual.atualizado_em == agora and igual.coletado_em == agora
    assert igual.visto_pela_ultima_vez == depois
    retificado = mesclar(dados, {"cnpq": [novo(f, depois, fim=date(2027, 2, 1))]}, depois)[0]
    assert retificado.atualizado_em == depois
    assert retificado.coletado_em == agora


def test_status_recalculado_com_a_data_de_hoje(fontes, agora):
    f = fontes["cnpq"]
    dados = mesclar([], {"cnpq": [novo(f, agora, fim=date(2026, 12, 20))]}, agora)
    assert dados[0].status == "aberto"
    depois = datetime(2026, 12, 21, 9, 0, tzinfo=FUSO)
    assert mesclar(dados, {}, depois)[0].status == "encerrado"
