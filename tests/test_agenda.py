import json
from datetime import datetime

import pytest

from coleta.agenda import main, na_hora
from coleta.normalizar import FUSO


def em(texto: str) -> datetime:
    return datetime.fromisoformat(texto).replace(tzinfo=FUSO)


@pytest.mark.parametrize(
    "ultima, agora, esperado",
    [
        ("2027-01-01 15:00", "2027-01-02 03:10", False),  # madrugada: a da tarde ainda vale
        ("2027-01-01 15:00", "2027-01-02 05:10", True),  # primeira depois das 5h
        ("2027-01-02 05:10", "2027-01-02 07:20", False),  # a da manhã já foi
        ("2027-01-02 05:10", "2027-01-02 14:59", False),
        ("2027-01-02 05:10", "2027-01-02 15:00", True),  # primeira depois das 15h
        ("2027-01-02 15:12", "2027-01-02 23:30", False),
        ("2027-01-01 15:12", "2027-01-02 21:43", True),  # o GitHub pulou a manhã inteira
        ("2027-01-02 14:50", "2027-01-02 15:20", True),  # coleta à mão antes do marco não conta
    ],
)
def test_coleta_so_no_primeiro_disparo_depois_de_cada_marco(ultima, agora, esperado):
    assert na_hora(em(ultima), em(agora)) is esperado


def test_hora_em_outro_fuso_vale_a_de_brasilia():
    # 08:05 UTC = 5h05 em Brasília
    assert na_hora(em("2027-01-01 15:00"), datetime.fromisoformat("2027-01-02T08:05:00+00:00"))
    assert not na_hora(em("2027-01-01 15:00"), datetime.fromisoformat("2027-01-02T07:55:00+00:00"))


def test_sem_coleta_anterior_ou_com_arquivo_estragado_coleta(tmp_path, capsys):
    arquivo = tmp_path / "saude_fontes.json"
    main([str(arquivo)])
    assert capsys.readouterr().out == "coletar=sim\n"
    for estragado in ("{ pela metade", '{"atualizado_em": null}', "[]"):
        arquivo.write_text(estragado, encoding="utf-8")
        main([str(arquivo)])
        assert capsys.readouterr().out == "coletar=sim\n"


def test_coleta_recente_nao_repete(tmp_path, capsys):
    arquivo = tmp_path / "saude_fontes.json"
    arquivo.write_text(json.dumps({"atualizado_em": datetime.now(FUSO).isoformat()}), encoding="utf-8")
    main([str(arquivo)])
    assert capsys.readouterr().out == "coletar=nao\n"
