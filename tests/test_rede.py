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
