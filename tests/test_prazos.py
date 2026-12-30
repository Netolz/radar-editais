"""Prazo no meio do texto: só data com rótulo de inscrição ou envio."""

from datetime import date

import pytest

from coleta.coletores.base import ler_html
from coleta.coletores.prazos import achar_prazos, linhas_visiveis
from coleta.normalizar import encontrar_datas

HOJE = date(2026, 12, 30)


def datas(*linhas):
    return [e.data for e in achar_prazos(list(linhas), HOJE).etapas]


@pytest.mark.parametrize(
    "linha, abertura, fim",
    [
        ("Inscrições: de 10 de setembro a 20 de outubro de 2026, até as 17h", date(2026, 9, 10), date(2026, 10, 20)),
        ("Período de inscrições | 08/06 a 26/06/2026", date(2026, 6, 8), date(2026, 6, 26)),
        ("Inscrição das propostas | De 03 a 31 de maio de 2027, até 17h", date(2027, 5, 3), date(2027, 5, 31)),
        ("Inscrição | De 1° de fevereiro até às 17h do dia 1° de julho de 2027", date(2027, 2, 1), date(2027, 7, 1)),
        ("Inscrições: de 20 de novembro a 15 de janeiro de 2027", date(2026, 11, 20), date(2027, 1, 15)),
        ("O prazo de envio vai de 18.06.2026 até 12.08.2026, às 18h.", date(2026, 6, 18), date(2026, 8, 12)),
        ("Pré-inscrição dos professores | 16/03/2027 a 09/04/2027.", date(2027, 3, 16), date(2027, 4, 9)),
        ("Inscrição das propostas | Até às 17h do dia 28 de abril de 2027", None, date(2027, 4, 28)),
    ],
)
def test_intervalo_separa_abertura_de_encerramento(linha, abertura, fim):
    achados = achar_prazos([linha], HOJE)
    assert [e.data for e in achados.etapas] == [fim]
    assert achados.abertura == abertura


@pytest.mark.parametrize(
    "linha",
    [
        "Resultado da análise das propostas | 10/03/2027",
        "Prazo para envio de dúvidas sobre o processo de inscrição | Até o dia 22 de fevereiro de 2027.",
        "Prazo recursal das inscrições: recurso até 18/12/2026",
        "14/01/2027 | Lista de inscritos do Edital nº 28/2023 - formato, pdf, 153kb",
        "Disponibilização do link para o envio das inscrições | 11/05/2027",
        "Em 16/12/2026, foi publicada a versão 1.1 da chamada, para ajustar a submissão de propostas.",
        "Publicado em 30/12/2026",
    ],
)
def test_data_que_nao_e_prazo_fica_de_fora(linha):
    assert datas(linha) == []


def test_inicio_do_prazo_e_abertura_e_nao_encerramento():
    achados = achar_prazos(
        [
            "Início do prazo para submissão das propostas | 31 de agosto de 2026",
            "Data limite para submissão das propostas | 2 de outubro de 2026",
        ],
        HOJE,
    )
    assert achados.abertura == date(2026, 8, 31)
    assert [e.data for e in achados.etapas] == [date(2026, 10, 2)]


def test_varias_edicoes_valem_a_vigente_e_as_seguintes():
    linhas = [f"Inscrição das propostas | Até 20 de fevereiro de {ano}" for ano in (2025, 2026, 2027, 2028)]
    # a de 2026 passou há mais de 300 dias do próximo prazo: é de outra edição
    assert datas(*linhas) == [date(2027, 2, 20), date(2028, 2, 20)]
    achados = achar_prazos(linhas, HOJE)
    assert "2026" not in achados.prazo.texto


def test_rotulo_numa_linha_e_data_na_seguinte():
    assert datas("Prazo para envio das propostas:", "até 15/03/2027") == [date(2027, 3, 15)]


def test_data_com_ponto_no_fim_da_frase():
    assert encontrar_datas("até as 18h do dia 28.05.2026.") == [date(2026, 5, 28)]
    assert encontrar_datas("versão 28.05.2026.1") == []


def test_linha_de_tabela_vira_uma_linha_so():
    html = "<table><tr><td><p>Submissão da proposta</p></td><td>20/02/2027</td></tr></table><p>a<br>b</p>"
    assert linhas_visiveis(ler_html(html).body) == ["Submissão da proposta | 20/02/2027", "a", "b"]


# ------------------------------------------------------------ prorrogação e reabertura


@pytest.mark.parametrize(
    "linhas, esperado",
    [
        (["Inscrições: 01/12/2026 a 15/01/2027", "Inscrições prorrogadas até 15/02/2027"], [date(2027, 2, 15)]),
        (["O prazo de inscrição foi prorrogado de 15/01/2027 para 15/02/2027."], [date(2027, 2, 15)]),
        (["Inscrições até 15/01/2027", "Retificação: inscrições até 15/02/2027"], [date(2027, 2, 15)]),
        (["Inscrições até 15/01/2027", "Publicada a prorrogação das inscrições até 15/02/2027"], [date(2027, 2, 15)]),
        (["Inscrições até 15/01/2027", "Prazo prorrogado até 15/02/2027"], [date(2027, 2, 15)]),
        # duas prorrogações seguidas
        (
            ["Inscrições até 05/01/2027", "Inscrições prorrogadas até 15/01/2027", "Inscrições prorrogadas até 15/02/2027"],
            [date(2027, 2, 15)],
        ),
        # a página já foi atualizada: o aviso repete a data, e a 1ª chamada continua valendo
        (
            ["1ª chamada: inscrições até 15/01/2027", "2ª chamada: inscrições até 15/02/2027",
             "Inscrições da 2ª chamada prorrogadas até 15/02/2027"],
            [date(2027, 1, 15), date(2027, 2, 15)],
        ),
        # prorrogar uma etapa não mexe na outra
        (
            ["Envio de pré-propostas até 10/01/2027", "Inscrições até 15/03/2027", "Inscrições prorrogadas até 30/03/2027"],
            [date(2027, 1, 10), date(2027, 3, 30)],
        ),
    ],
)
def test_prorrogacao_substitui_o_prazo_antigo(linhas, esperado):
    assert datas(*linhas) == esperado


def test_prorrogacao_guarda_a_abertura():
    achados = achar_prazos(["Inscrições: 01/12/2026 a 15/01/2027", "Inscrições prorrogadas até 15/02/2027"], HOJE)
    assert achados.abertura == date(2026, 12, 1)


def test_reabertura_da_tabela_da_capes():
    # OBEDUC-EI: sem a terceira linha, o edital saía "encerrado" oito dias antes da hora
    linhas = [
        "Início do período de submissão de propostas | 24/08/2026",
        "Encerramento do período de submissão de propostas | 05/10/2026",
        "Reabertura do período de submissão de propostas | Da data de publicação do Edital de Alteração no "
        "Diário Oficial da União até as 17h (horário oficial de Brasília) do dia 13/10/2026",
    ]
    assert datas(*linhas)[-1] == date(2026, 10, 13)


@pytest.mark.parametrize(
    "linha",
    [
        "09/07/2026 | Prorrogação do Edital nº 1/2026 - Inscrições, formato pdf, 65,6kb",
        "Retificação do edital publicada em 10/01/2027: regras para inscrição",
        "O prazo de execução dos projetos poderá ser prorrogado até 31/12/2028",
        "Inscrições suspensas em 20/12/2026 por decisão judicial",
    ],
)
def test_aviso_que_nao_muda_o_prazo_fica_de_fora(linha):
    assert datas(linha) == []
