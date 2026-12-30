import httpx
import pytest

from coleta.rede import USER_AGENT, BloqueadoPorRobots, ErroRede, Rede


class Relogio:
    def __init__(self):
        self.t = 0.0
        self.esperas: list[float] = []

    def agora(self):
        return self.t

    def dormir(self, s):
        self.esperas.append(round(s, 3))
        self.t += s


def montar(responder, relogio=None, robots=False):
    relogio = relogio or Relogio()
    return Rede(
        transporte=httpx.MockTransport(responder),
        dormir=relogio.dormir,
        relogio=relogio.agora,
        respeitar_robots=robots,
    ), relogio


def test_user_agent_tem_email_de_contato():
    vistos = []

    def responder(req):
        vistos.append(req.headers["user-agent"])
        return httpx.Response(200, text="ok")

    rede, _ = montar(responder)
    rede.baixar("https://exemplo.gov.br/a")
    assert vistos == [USER_AGENT]
    assert "@" in USER_AGENT


def test_um_pedido_por_segundo_por_dominio():
    rede, relogio = montar(lambda req: httpx.Response(200, text="ok"))
    rede.baixar("https://a.gov.br/1")
    rede.baixar("https://a.gov.br/2")
    rede.baixar("https://b.gov.br/1")  # outro domínio não espera
    assert relogio.esperas == [1.0]


def test_tres_tentativas_com_espera_crescente():
    respostas = iter([httpx.Response(503), httpx.Response(503), httpx.Response(200, text="ok")])
    rede, relogio = montar(lambda req: next(respostas))
    assert rede.baixar("https://a.gov.br/x").texto == "ok"
    assert [e for e in relogio.esperas if e >= 2] == [2.0, 4.0]


def test_desiste_depois_de_tres_tentativas():
    def responder(req):
        raise httpx.ConnectTimeout("demorou")

    rede, _ = montar(responder)
    with pytest.raises(ErroRede, match="3 tentativas"):
        rede.baixar("https://a.gov.br/x")


def test_erro_404_nao_insiste():
    chamadas = []

    def responder(req):
        chamadas.append(1)
        return httpx.Response(404)

    rede, _ = montar(responder)
    with pytest.raises(ErroRede, match="404"):
        rede.baixar("https://a.gov.br/x")
    assert len(chamadas) == 1


def test_respeita_robots_txt():
    def responder(req):
        if req.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /privado/\n")
        return httpx.Response(200, text="ok")

    rede, _ = montar(responder, robots=True)
    assert rede.baixar("https://a.gov.br/publico").texto == "ok"
    with pytest.raises(BloqueadoPorRobots):
        rede.baixar("https://a.gov.br/privado/x")


def test_segue_meta_refresh():
    def responder(req):
        if req.url.path == "/1":
            return httpx.Response(200, text="<meta http-equiv=\"refresh\" content=\"0; URL='https://a.gov.br/1/nome'\"/>")
        return httpx.Response(200, text="pagina final")

    rede, _ = montar(responder)
    resposta = rede.baixar("https://a.gov.br/1")
    assert resposta.texto == "pagina final"
    assert resposta.url == "https://a.gov.br/1/nome"


# ------------------------------------------------------------ red test da fase 1


def test_robots_fora_do_ar_nao_libera_e_tenta_de_novo_depois():
    pedidos = []
    estado = {"robots": 503}

    def responder(req):
        pedidos.append(req.url.path)
        if req.url.path == "/robots.txt":
            return httpx.Response(estado["robots"], text="")
        return httpx.Response(200, text="ok")

    rede, _ = montar(responder, robots=True)
    with pytest.raises(ErroRede, match="robots.txt indisponível"):
        rede.baixar("https://a.gov.br/x")
    assert "/x" not in pedidos
    estado["robots"] = 404  # voltou: sem robots.txt, tudo liberado
    assert rede.baixar("https://a.gov.br/x").texto == "ok"


def test_respeita_retry_after_do_429():
    respostas = iter([httpx.Response(429, headers={"Retry-After": "30"}), httpx.Response(200, text="ok")])
    rede, relogio = montar(lambda req: next(respostas))
    assert rede.baixar("https://a.gov.br/x").texto == "ok"
    assert 30.0 in relogio.esperas


def test_codificacao_declarada_so_no_html():
    corpo = '<html><head><meta charset="iso-8859-1"></head><body>Inscrições</body></html>'.encode("latin-1")

    def responder(req):
        return httpx.Response(200, content=corpo, headers={"content-type": "text/html"})

    rede, _ = montar(responder)
    assert "Inscrições" in rede.baixar("https://a.gov.br/x").texto


def test_sem_charset_nenhum_vale_utf8():
    corpo = "<html><body>Inscrições</body></html>".encode("utf-8")
    rede, _ = montar(lambda req: httpx.Response(200, content=corpo, headers={"content-type": "text/html"}))
    assert "Inscrições" in rede.baixar("https://a.gov.br/x").texto


def test_site_travado_nao_prende_a_coleta_inteira():
    """gov.br parado: 37 páginas da Capes levavam 56 minutos de espera."""
    relogio = Relogio()
    pedidos = []

    def responder(request):
        pedidos.append(request.url.host)
        if request.url.host == "bom.br":
            return httpx.Response(200, text="ok")
        relogio.t += 30
        raise httpx.ReadTimeout("parado", request=request)

    rede, _ = montar(responder, relogio)
    for i in range(37):
        with pytest.raises(ErroRede):
            rede.baixar(f"https://parado.br/{i}")
    assert relogio.t < 6 * 60
    assert rede.baixar("https://bom.br/").texto == "ok"  # os outros sites seguem


def test_pagina_com_erro_isolado_nao_desliga_o_site():
    def responder(request):
        return httpx.Response(500 if request.url.path.startswith("/ruim") else 200, text="ok")

    rede, _ = montar(responder)
    for i in range(8):
        with pytest.raises(ErroRede):
            rede.baixar(f"https://a.br/ruim{i}")
        assert rede.baixar(f"https://a.br/bom{i}").texto == "ok"
