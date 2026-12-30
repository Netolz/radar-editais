"""Portão de qualidade e issues: o que decide se a coleta vai para o site."""

import json
from datetime import date, timedelta

import pytest

from coleta.__main__ import executar, main
from coleta.modelos import Etapa
from coleta.normalizar import criar_edital
from coleta.portao import conferir, montar_avisos, sincronizar_issues
from coleta.rede import Rede

FIM_LONGE = date(2027, 3, 31)


def edital(fonte, agora, n, fim=FIM_LONGE):
    return criar_edital(
        fonte=fonte,
        agora=agora,
        id=f"{fonte.id}-2026-{n}",
        titulo=f"Chamada nº {n}/2026",
        url=f"https://exemplo.gov.br/{fonte.id}/{n}",
        etapas=[Etapa(nome="Inscrições", data=fim)],
    )


def arquivo(editais):
    return {"editais": [e.model_dump(mode="json") for e in editais]}


@pytest.fixture
def dez(fontes, agora):
    return [edital(fontes["cnpq"], agora, n) for n in range(1, 11)]


def com_vencidos(editais, quantos, agora):
    """Como um bug nas datas deixaria os primeiros editais: já encerrados."""
    ontem = agora.date() - timedelta(days=1)
    return [
        e.model_copy(update={"etapas": [Etapa(nome="Inscrições", data=ontem)]}) if i < quantos else e
        for i, e in enumerate(editais)
    ]


# ---------------------------------------------------------------- portão


def test_queda_de_metade_nos_abertos_bloqueia(dez, agora):
    motivos = conferir(dez, arquivo(com_vencidos(dez, 5, agora)), agora.date())
    assert len(motivos) == 1
    assert "10" in motivos[0] and "5" in motivos[0]


def test_queda_de_40_por_cento_ainda_passa(dez, agora):
    assert conferir(dez, arquivo(com_vencidos(dez, 4, agora)), agora.date()) == []


def test_edital_que_venceu_pela_data_nao_conta_como_queda(fontes, agora):
    """Virada do ano: 8 de 10 vencem no mesmo dia, e isso não é defeito da coleta."""
    f = fontes["transferegov"]
    editais = [edital(f, agora, n, date(2026, 12, 31) if n <= 8 else FIM_LONGE) for n in range(1, 11)]
    assert conferir(editais, arquivo(editais), date(2027, 1, 1)) == []


def test_campo_obrigatorio_vazio_bloqueia_mesmo_aceitando_a_queda(dez, agora):
    dados = arquivo(dez)
    for e in dados["editais"][:6]:
        e["titulo"] = ""
    motivos = conferir(dez, dados, agora.date(), aceitar_queda=True)
    assert len(motivos) == 1
    assert "6 de 10" in motivos[0] and "titulo" in motivos[0]


def test_queda_conferida_por_uma_pessoa_pode_ser_aceita(dez, agora):
    dados = arquivo(com_vencidos(dez, 9, agora))
    assert conferir(dez, dados, agora.date(), aceitar_queda=True) == []


def test_primeira_coleta_nao_tem_com_que_comparar(dez, agora):
    assert conferir([], arquivo(dez), agora.date()) == []


def test_comando_mantem_os_editais_anteriores_e_a_saude_nova(tmp_path, fontes, agora):
    f = fontes["cnpq"]
    longe = agora.date() + timedelta(days=36500)  # o comando usa o relógio de verdade
    boa = [edital(f, agora, n, longe) for n in range(1, 11)]
    antes, dados = tmp_path / "antes", tmp_path / "dados"
    executar([f], Rede(), antes, agora, {"cnpq": lambda *_: boa})
    executar([f], Rede(), dados, agora, {"cnpq": lambda *_: boa[:5] + com_vencidos(boa[5:], 5, agora)})
    saude_nova = (dados / "saude_fontes.json").read_bytes()

    argumentos = ["portao", "--antes", str(antes), "--dados", str(dados), "--avisos", str(tmp_path / "a.json")]
    assert main(argumentos) == 0

    assert (dados / "editais.json").read_bytes() == (antes / "editais.json").read_bytes()
    assert (dados / "saude_fontes.json").read_bytes() == saude_nova
    avisos = json.loads((tmp_path / "a.json").read_text(encoding="utf-8"))
    assert len(avisos) == 1


def test_comando_deixa_passar_a_coleta_boa(tmp_path, fontes, agora):
    f = fontes["cnpq"]
    antes, dados = tmp_path / "antes", tmp_path / "dados"
    executar([f], Rede(), antes, agora, {"cnpq": lambda *_: [edital(f, agora, 1)]})
    executar([f], Rede(), dados, agora, {"cnpq": lambda *_: [edital(f, agora, 1), edital(f, agora, 2)]})
    nova = (dados / "editais.json").read_bytes()
    main(["portao", "--antes", str(antes), "--dados", str(dados), "--avisos", str(tmp_path / "a.json")])
    assert (dados / "editais.json").read_bytes() == nova
    assert json.loads((tmp_path / "a.json").read_text(encoding="utf-8")) == {}


# ---------------------------------------------------------------- fontes com problema


@pytest.fixture
def rodar_cnpq(tmp_path, fontes, agora):
    """Cada chamada é uma coleta do CNPq, 9 horas depois da anterior."""
    f = fontes["cnpq"]
    vez = iter(range(100))

    def quebra(*_):
        raise RuntimeError("marcador ausente")

    def rodar(como):
        quando = agora + timedelta(hours=9 * next(vez))
        itens = [edital(f, agora, n) for n in range(1, 6)]
        coletor = {"boa": lambda *_: itens, "falha": quebra, "zerada": lambda *_: []}[como]
        executar([f], Rede(), tmp_path, quando, {"cnpq": coletor})
        saude = json.loads((tmp_path / "saude_fontes.json").read_text(encoding="utf-8"))
        return montar_avisos([], list(fontes.values()), saude)

    return rodar


@pytest.mark.parametrize("seguidas", [("falha", "falha"), ("zerada", "zerada"), ("falha", "zerada")])
def test_segunda_coleta_seguida_com_problema_vira_aviso(rodar_cnpq, seguidas):
    assert rodar_cnpq("boa") == {}
    assert rodar_cnpq(seguidas[0]) == {}
    avisos = rodar_cnpq(seguidas[1])
    assert len(avisos) == 1
    assert "CNPq" in next(iter(avisos))


def test_coleta_boa_no_meio_recomeca_a_contagem(rodar_cnpq):
    for como in ("boa", "falha", "boa", "falha"):
        assert rodar_cnpq(como) == {}


# ---------------------------------------------------------------- issues


class GitHubFalso:
    """Guarda as issues em memória e responde como o comando gh."""

    def __init__(self):
        self.issues = []

    def __call__(self, *args):
        opcao = {args[i]: args[i + 1] for i in range(len(args) - 1) if args[i].startswith("--")}
        if args[:2] == ("issue", "list"):
            return json.dumps(
                [
                    {"number": i["number"], "title": i["title"]}
                    for i in self.issues
                    if i["aberta"] and i["etiqueta"] == opcao["--label"]
                ]
            )
        if args[:2] == ("issue", "create"):
            nova = {"title": opcao["--title"], "etiqueta": opcao["--label"], "corpo": opcao["--body"]}
            self.issues.append({"number": len(self.issues) + 1, "aberta": True, **nova})
        elif args[:2] == ("issue", "close"):
            next(i for i in self.issues if i["number"] == int(args[2]))["aberta"] = False
        return ""

    def situacao(self):
        return [(i["title"], i["aberta"]) for i in self.issues]


def test_issue_abre_uma_vez_fecha_ao_resolver_e_abre_de_novo_se_voltar():
    gh = GitHubFalso()
    problema = {"Fonte com problema: CNPq": "detalhes"}
    sincronizar_issues(problema, gh)
    sincronizar_issues(problema, gh)
    assert gh.situacao() == [("Fonte com problema: CNPq", True)]
    sincronizar_issues({}, gh)
    assert gh.situacao() == [("Fonte com problema: CNPq", False)]
    sincronizar_issues(problema, gh)
    assert gh.situacao() == [("Fonte com problema: CNPq", False), ("Fonte com problema: CNPq", True)]


def test_issue_aberta_por_uma_pessoa_nao_e_fechada_pelo_robo():
    gh = GitHubFalso()
    gh.issues.append({"number": 1, "title": "Sugestão", "aberta": True, "etiqueta": "ideia", "corpo": ""})
    sincronizar_issues({}, gh)
    assert gh.situacao() == [("Sugestão", True)]


def test_sem_o_arquivo_de_avisos_nenhuma_issue_e_fechada(tmp_path, monkeypatch):
    """Arquivo que falta é erro do workflow, não "nenhum problema"."""
    pedidos = []
    monkeypatch.setattr("coleta.__main__.sincronizar_issues", pedidos.append)
    with pytest.raises(FileNotFoundError):
        main(["avisar", str(tmp_path / "nao-existe.json")])
    assert pedidos == []
