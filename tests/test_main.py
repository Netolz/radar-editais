import json
from datetime import date, timedelta

from coleta.__main__ import executar
from coleta.modelos import Etapa
from coleta.normalizar import criar_edital
from coleta.rede import Rede


def edital(fonte, agora, n):
    return criar_edital(
        fonte=fonte,
        agora=agora,
        id=f"{fonte.id}-2026-{n}",
        titulo=f"Chamada nº {n}/2026",
        url=f"https://exemplo.gov.br/{fonte.id}/{n}",
        etapas=[Etapa(nome="Inscrições", data=date(2027, 1, n))],
    )


def test_uma_fonte_com_erro_nao_derruba_as_outras(tmp_path, fontes, agora):
    def quebra(fonte, rede, agora):
        raise RuntimeError("layout mudou")

    def funciona(fonte, rede, agora):
        return [edital(fonte, agora, 1), edital(fonte, agora, 2)]

    relatorio = executar(
        [fontes["cnpq"], fontes["fapesp"]], Rede(), tmp_path, agora, {"cnpq": quebra, "fapesp": funciona}
    )
    assert [r.ok for r in relatorio.resultados] == [False, True]

    dados = json.loads((tmp_path / "editais.json").read_text(encoding="utf-8"))
    assert dados["total"] == 2
    assert {e["fonte_id"] for e in dados["editais"]} == {"fapesp"}

    saude = json.loads((tmp_path / "saude_fontes.json").read_text(encoding="utf-8"))["fontes"]
    assert saude["cnpq"]["situacao"] == "falha"
    assert "layout mudou" in saude["cnpq"]["mensagem"]
    assert saude["cnpq"]["falhas_seguidas"] == 1
    assert saude["fapesp"]["situacao"] == "ok"
    assert saude["fapesp"]["itens"] == 2


def test_zero_itens_numa_fonte_que_trazia_itens_dispara_alarme(tmp_path, fontes, agora):
    f = fontes["cnpq"]
    executar([f], Rede(), tmp_path, agora, {"cnpq": lambda *_: [edital(f, agora, 1)]})
    depois = agora + timedelta(hours=12)
    relatorio = executar([f], Rede(), tmp_path, depois, {"cnpq": lambda *_: []})

    assert relatorio.resultados[0].situacao == "zerada"
    saude = json.loads((tmp_path / "saude_fontes.json").read_text(encoding="utf-8"))["fontes"]["cnpq"]
    assert saude["zeradas_seguidas"] == 1
    # coleta zerada não conta como ausência: o edital continua normal
    dados = json.loads((tmp_path / "editais.json").read_text(encoding="utf-8"))
    assert dados["editais"][0]["coletas_ausente"] == 0


def test_json_gravado_e_valido_e_releitura_mantem_coletado_em(tmp_path, fontes, agora):
    f = fontes["cnpq"]
    executar([f], Rede(), tmp_path, agora, {"cnpq": lambda fonte, rede, ag: [edital(f, ag, 1)]})
    depois = agora + timedelta(days=1)
    executar([f], Rede(), tmp_path, depois, {"cnpq": lambda fonte, rede, ag: [edital(f, ag, 1)]})
    e = json.loads((tmp_path / "editais.json").read_text(encoding="utf-8"))["editais"][0]
    assert e["coletado_em"] == agora.isoformat()
    assert e["visto_pela_ultima_vez"] == depois.isoformat()


def test_fonte_com_problema_nao_faz_o_comando_falhar(tmp_path, monkeypatch, fontes):
    """O robô da fase 3 precisa seguir para o commit mesmo com uma fonte em falha."""
    import coleta.__main__ as principal

    def quebra(fonte, rede, agora):
        raise RuntimeError("fora do ar")

    monkeypatch.setattr(principal, "COLETORES", {"cnpq": quebra})
    monkeypatch.setattr(principal, "executar", lambda f, r, p, a: principal.Relatorio(
        resultados=[principal.Resultado("cnpq", ok=False, situacao="falha", mensagem="fora do ar")]
    ))
    assert principal.main(["rodar", "--fonte", "cnpq", "--dados", str(tmp_path)]) == 0
    assert principal.main(["rodar", "--fonte", "cnpq", "--dados", str(tmp_path), "--estrito"]) == 1


def test_sem_falha_desde_mede_a_sequencia_de_coletas_boas(tmp_path, fontes, agora):
    def coletar(quando, ok=True):
        def coletor(fonte, rede, agora):
            if not ok:
                raise RuntimeError("fora do ar")
            return [edital(fonte, agora, 1)]

        executar([fontes["cnpq"]], Rede(), tmp_path, quando, {"cnpq": coletor})
        saude = json.loads((tmp_path / "saude_fontes.json").read_text(encoding="utf-8"))
        return saude["fontes"]["cnpq"]["sem_falha_desde"]

    assert coletar(agora) == agora.isoformat()
    assert coletar(agora + timedelta(days=1)) == agora.isoformat()
    assert coletar(agora + timedelta(days=2), ok=False) is None
    volta = agora + timedelta(days=3)
    assert coletar(volta) == volta.isoformat()
    # uma semana sem coletar não conta como uma semana sem erro
    depois = volta + timedelta(days=7)
    assert coletar(depois) == depois.isoformat()


def test_fonte_pequena_vazia_de_verdade_deixa_de_ser_alarme(tmp_path, fontes, agora):
    """MinC com 1 edital que saiu da página: ficava "zerada" e aberto para sempre."""
    f = fontes["minc"]

    def rodar(dia, itens, fonte=f):
        r = executar([fonte], Rede(), tmp_path, agora + timedelta(days=dia), {fonte.id: lambda *_: itens})
        return r.resultados[0].situacao, r.editais[0].status

    e = edital(f, agora, 1).model_copy(update={"etapas": [], "data_encerramento": None, "fluxo_continuo": True})
    rodar(0, [e])
    assert [rodar(d, [])[0] for d in (1, 2, 3)] == ["zerada"] * 3
    assert rodar(4, [])[0] == "ok"  # quarta vez seguida: está vazia mesmo
    assert [rodar(d, [])[1] for d in (5, 6, 7)] == ["fluxo contínuo", "fluxo contínuo", "retirado da fonte"]


def test_fonte_grande_zerada_continua_em_alarme(tmp_path, fontes, agora):
    f = fontes["cnpq"]
    itens = [edital(f, agora, n) for n in range(1, 6)]
    executar([f], Rede(), tmp_path, agora, {"cnpq": lambda *_: itens})
    for dia in range(1, 8):
        r = executar([f], Rede(), tmp_path, agora + timedelta(days=dia), {"cnpq": lambda *_: []})
        assert r.resultados[0].situacao == "zerada"


def sem_prazo(fonte, agora, n):
    sem_data = {"etapas": [], "data_encerramento": None, "status": "sem prazo informado"}
    return edital(fonte, agora, n).model_copy(update=sem_data)


def test_fonte_que_perde_mais_da_metade_dos_abertos_de_uma_vez_dispara_alarme(tmp_path, fontes, agora):
    """Lista que passa a vir pela metade: 2 dias depois, tudo virava "retirado da fonte" sem aviso."""
    f = fontes["embrapii"]
    todos = [sem_prazo(f, agora, n) for n in range(1, 9)]

    def rodar(dia, itens):
        return executar([f], Rede(), tmp_path, agora + timedelta(days=dia), {f.id: lambda *_: itens})

    rodar(0, todos)
    r = rodar(1, todos[:3])
    assert r.resultados[0].situacao == "incompleta"
    assert "5 de 8" in r.resultados[0].mensagem
    assert all(e.coletas_ausente == 0 for e in r.editais)
    # quarta vez seguida: a fonte mudou mesmo, e as ausências começam a contar
    assert [rodar(d, todos[:3]).resultados[0].ok for d in (2, 3, 4)] == [False, False, True]
    assert [rodar(d, todos[:3]).resultados[0].ok for d in (5, 6)] == [True, True]


def test_queda_por_prazo_vencido_ou_troca_de_endereco_nao_e_alarme(tmp_path, fontes, agora):
    f = fontes["cnpq"]
    vencem = [edital(f, agora, n) for n in range(1, 7)]  # 01 a 06/01/2027
    ficam = [sem_prazo(f, agora, n) for n in (20, 21)]
    executar([f], Rede(), tmp_path, agora, {"cnpq": lambda *_: vencem + ficam})
    janeiro = agora + timedelta(days=30)  # 08/01/2027
    r = executar([f], Rede(), tmp_path, janeiro, {"cnpq": lambda *_: ficam})
    assert r.resultados[0].ok

    novos = [sem_prazo(f, janeiro, n) for n in range(10, 18)]
    executar([f], Rede(), tmp_path, janeiro, {"cnpq": lambda *_: novos})
    mudou = [e.model_copy(update={"url": e.url + "/nova", "id": e.id + "-x"}) for e in novos]
    r = executar([f], Rede(), tmp_path, janeiro + timedelta(days=1), {"cnpq": lambda *_: mudou})
    assert r.resultados[0].ok
