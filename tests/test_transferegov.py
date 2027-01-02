import io
import json
import zipfile
from datetime import date

import pytest

from conftest import ler_fixture, rede_falsa
from coleta.coletores import transferegov
from coleta.coletores.base import ErroColeta

BASE = "https://api-publica.transferegov.gestao.gov.br"
ATUALIZACAO = f"{BASE}/discricionarias/data-atualizacao"
PARCERIAS = BASE + "/parcerias/programa?ano_programa={}&tamanho_da_pagina=100&pagina=1"


def zipado(nome: str, texto: str) -> bytes:
    saida = io.BytesIO()
    with zipfile.ZipFile(saida, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(nome, texto.encode("utf-8-sig"))
    return saida.getvalue()


@pytest.fixture
def paginas():
    vazio = json.dumps({"data": [], "total_pages": 1})
    return {
        ATUALIZACAO: '{"data_ultima_atualizacao": "2026-12-30T11:26:51"}',
        BASE + transferegov.CSV_DATA_CARGA: zipado("data_carga_siconv.csv", "data_carga\n30/12/2026 06:33:54\n"),
        BASE + transferegov.CSV_PROGRAMAS: zipado(
            "siconv_programa.csv", ler_fixture("transferegov_programas_2026-12-30.csv")
        ),
        f"{BASE}/discricionarias/todos-programas?id_programa=56385&tamanho_da_pagina=1": ler_fixture(
            "transferegov_programa_56385_2026-12-30.json"
        ),
        PARCERIAS.format(2025): vazio,
        PARCERIAS.format(2026): ler_fixture("transferegov_parcerias_2026-12-30.json"),
    }


@pytest.fixture
def editais(fontes, dia30, paginas):
    return {e.id: e for e in transferegov.coletar(fontes["transferegov"], rede_falsa(paginas), dia30)}


def test_so_programas_disponibilizados_com_janela_voluntaria_aberta(editais):
    # o CSV da fixture também tem CADASTRADO, INATIVO, janela vencida e só emenda
    assert set(editais) == {
        "transferegov-56045",
        "transferegov-56385",
        "transferegov-56398",
        "transferegov-56716",
        "transferegov-parcerias-174",
    }


def test_campos_de_um_programa(editais):
    e = editais["transferegov-56385"]
    assert e.orgao == "Ministério da Educação"
    assert e.data_abertura == date(2026, 3, 10)
    assert e.data_encerramento == date(2026, 12, 31)
    assert e.prazo_texto == "Recebimento de propostas: 10/03/2026 a 31/12/2026"
    assert e.status == "encerrando"
    assert e.tipo_apoio == ["não reembolsável"]
    assert "educacao" in e.temas
    assert e.resumo.startswith("Fomentar exclusivamente as ações")
    assert "id=56385" in e.url


def test_ufs_e_publico_vem_de_todas_as_linhas_do_programa(editais):
    e = editais["transferegov-56398"]
    assert e.abrangencia == ["BA"]
    assert set(e.publico_alvo) == {"município", "estado", "consórcio público"}


def test_ministerio_da_agricultura_nao_e_tema_cultura(editais):
    assert "agro" in editais["transferegov-56045"].temas
    assert "cultura" not in editais["transferegov-56045"].temas


def test_programa_sem_descricao_na_consulta_continua(editais):
    # só o 56385 tem a consulta na rede falsa; os outros recebem 404
    assert editais["transferegov-56716"].resumo.startswith("Programa ")


def test_parcerias_so_disponibilizado_e_aberto_a_todos(editais):
    e = editais["transferegov-parcerias-174"]
    assert e.titulo == "LIR - COPA FEMININA 2027"
    assert (e.data_abertura, e.data_encerramento) == (date(2026, 12, 1), date(2027, 1, 31))
    assert e.tipo_apoio == ["incentivo fiscal"]
    assert e.publico_alvo == ["cooperativa"]


@pytest.mark.parametrize("carga, aceita", [("28/12/2026 06:00:00", True), ("27/12/2026 06:00:00", False)])
def test_arquivo_com_mais_de_dois_dias_e_falha(fontes, dia30, paginas, carga, aceita):
    paginas[BASE + transferegov.CSV_DATA_CARGA] = zipado("d.csv", f"data_carga\n{carga}\n")
    rede = rede_falsa(paginas)
    if aceita:
        assert transferegov.coletar(fontes["transferegov"], rede, dia30)
    else:
        with pytest.raises(ErroColeta, match="parados desde 27/12/2026"):
            transferegov.coletar(fontes["transferegov"], rede, dia30)


@pytest.mark.parametrize(
    "conteudo, mensagem",
    [
        (b"<html>manutencao</html>", "ZIP"),
        (zipado("a.csv", "ID_PROGRAMA;NOME\n1;x\n"), "colunas sumiram"),
    ],
)
def test_arquivo_estragado_e_falha(fontes, dia30, paginas, conteudo, mensagem):
    paginas[BASE + transferegov.CSV_PROGRAMAS] = conteudo
    with pytest.raises(ErroColeta, match=mensagem):
        transferegov.coletar(fontes["transferegov"], rede_falsa(paginas), dia30)


def test_nome_do_orgao():
    assert transferegov.nome_do_orgao("MINISTERIO DA JUSTICA E SEGURANCA PUBLICA") == (
        "Ministério da Justiça e Segurança Pública"
    )


def test_programa_sem_descricao_fica_marcado_como_incompleto(editais):
    # a consulta do 56045 responde 404 na fixture: o resumo antigo não pode ser trocado
    assert editais["transferegov-56045"].incompleto
    assert not editais["transferegov-56385"].incompleto


def test_parceria_leva_para_a_pagina_do_programa_e_nao_para_o_json_da_api(fontes, dia30):
    itens = json.loads(ler_fixture("transferegov_parcerias_2026-12-30.json"))["data"]
    abertos = [e for i in itens if (e := transferegov.montar_parceria(i, fontes["transferegov"], dia30))]
    assert abertos
    for e in abertos:
        numero = e.id.rsplit("-", 1)[1]
        assert e.url == (
            "https://parcerias.transferegov.sistema.gov.br/ep-atos-prep-web/atos-prep/programa/detalhamento/" + numero
        )


def test_parceria_de_orgao_em_maiusculas_sai_escrita_normal(fontes, dia30):
    item = next(i for i in json.loads(ler_fixture("transferegov_parcerias_2026-12-30.json"))["data"] if i["id_programa"] == 174)
    assert transferegov.montar_parceria(item, fontes["transferegov"], dia30).orgao == "Ministério do Meio Ambiente"
    item = {**item, "nm_ente_superior": "ESTADO DE RORAIMA"}
    assert transferegov.montar_parceria(item, fontes["transferegov"], dia30).orgao == "Estado de Roraima"
