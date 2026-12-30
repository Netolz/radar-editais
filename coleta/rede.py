"""Acesso educado aos sites das fontes.

User-Agent com e-mail de contato, no máximo 1 requisição por segundo por
domínio, timeout de 30 s, 3 tentativas com espera crescente e respeito ao
robots.txt. Os testes nunca usam a rede: passam um transporte falso do httpx.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import Callable
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import httpx

EMAIL_CONTATO = "netolzradardeeditais@gmail.com"
USER_AGENT = f"RadarEditais/0.1 (+https://github.com/Netolz/radar-editais; {EMAIL_CONTATO})"
TIMEOUT_S = 30.0
INTERVALO_POR_DOMINIO_S = 1.0
TENTATIVAS = 3
FALHAS_PARA_DESISTIR = 3  # endereços seguidos sem resposta: o site está fora do ar
ESPERA_INICIAL_S = 2.0  # 2 s, depois 4 s
ESPERA_MAXIMA_S = 120.0  # teto para o Retry-After de um 429

_RE_META_CHARSET = re.compile(rb"""<meta[^>]+charset=["']?\s*([a-zA-Z0-9_\-]+)""", re.IGNORECASE)

_RE_META_REFRESH = re.compile(
    r"""<meta[^>]+http-equiv=["']?refresh["']?[^>]*content=["']?\s*\d+\s*;\s*url=['"]?([^'">\s]+)""",
    re.IGNORECASE,
)


class ErroRede(Exception):
    """A página não pôde ser baixada depois das tentativas."""


class PaginaRecusada(ErroRede):
    """O site respondeu, mas com erro definitivo para esta URL (404, 403...)."""


class BloqueadoPorRobots(ErroRede):
    """O robots.txt do site não permite acessar esta URL."""


@dataclass
class Resposta:
    url: str  # endereço final, depois dos redirecionamentos
    status: int
    texto: str
    segundos: float


class Rede:
    def __init__(
        self,
        transporte: httpx.BaseTransport | None = None,
        dormir: Callable[[float], None] = time.sleep,
        relogio: Callable[[], float] = time.monotonic,
        respeitar_robots: bool = True,
    ) -> None:
        self._cliente = httpx.Client(
            headers={"User-Agent": USER_AGENT, "Accept-Language": "pt-BR,pt;q=0.9"},
            timeout=TIMEOUT_S,
            follow_redirects=True,
            transport=transporte,
        )
        self._dormir = dormir
        self._relogio = relogio
        self._ultimo_acesso: dict[str, float] = {}
        self._falhas_seguidas: dict[str, int] = {}
        self._robots: dict[str, RobotFileParser] = {}
        self._respeitar_robots = respeitar_robots

    def fechar(self) -> None:
        self._cliente.close()

    def __enter__(self) -> "Rede":
        return self

    def __exit__(self, *_: object) -> None:
        self.fechar()

    def _esperar_vez(self, dominio: str) -> None:
        ultimo = self._ultimo_acesso.get(dominio)
        if ultimo is not None:
            falta = INTERVALO_POR_DOMINIO_S - (self._relogio() - ultimo)
            if falta > 0:
                self._dormir(falta)
        self._ultimo_acesso[dominio] = self._relogio()

    def _get(self, url: str) -> httpx.Response:
        self._esperar_vez(urlsplit(url).netloc.lower())
        inicio = self._relogio()
        resposta = self._cliente.get(url)
        resposta.extensions["segundos_radar"] = self._relogio() - inicio
        return resposta

    def _permitido(self, url: str) -> bool:
        if not self._respeitar_robots:
            return True
        partes = urlsplit(url)
        base = f"{partes.scheme}://{partes.netloc}"
        regras = self._robots.get(base)
        if regras is None:
            regras = RobotFileParser()
            try:
                resp = self._tentar(base + "/robots.txt")
            except ErroRede as erro:
                # robots.txt fora do ar (5xx, timeout): na dúvida, não acessa.
                # Não guarda a decisão: a próxima execução tenta de novo.
                raise ErroRede(f"robots.txt indisponível em {base}: {erro}") from erro
            if resp.status_code in (401, 403):
                regras.disallow_all = True
            elif resp.status_code >= 400:
                regras.allow_all = True  # sem robots.txt (404): tudo liberado
            else:
                regras.parse(resp.text.splitlines())
            self._robots[base] = regras
        return regras.can_fetch(USER_AGENT, url)

    def _tentar(self, url: str) -> httpx.Response:
        """Até 3 tentativas para erros passageiros (rede, 429, 5xx), com espera crescente.

        Com 429, respeita o Retry-After do site (até ESPERA_MAXIMA_S).
        """
        dominio = urlsplit(url).netloc.lower()
        if self._falhas_seguidas.get(dominio, 0) >= FALHAS_PARA_DESISTIR:
            raise ErroRede(f"{dominio} parou de responder nesta execução; {url} não foi tentada")
        ultimo_erro = "erro desconhecido"
        espera = 0.0
        for tentativa in range(TENTATIVAS):
            if tentativa:
                self._dormir(max(espera, ESPERA_INICIAL_S * 2 ** (tentativa - 1)))
            espera = 0.0
            try:
                resp = self._get(url)
            except httpx.HTTPError as erro:
                ultimo_erro = f"{type(erro).__name__}: {erro}"
                continue
            if resp.status_code == 429 or resp.status_code >= 500:
                ultimo_erro = f"HTTP {resp.status_code}"
                pedido = resp.headers.get("retry-after", "").strip()
                if resp.status_code == 429 and pedido.isdigit():
                    espera = min(float(pedido), ESPERA_MAXIMA_S)
                continue
            self._falhas_seguidas[dominio] = 0
            return resp
        self._falhas_seguidas[dominio] = self._falhas_seguidas.get(dominio, 0) + 1
        raise ErroRede(f"{ultimo_erro} em {url} depois de {TENTATIVAS} tentativas")

    def baixar_bytes(self, url: str) -> bytes:
        """Arquivo binário (ZIP de dados abertos), com as mesmas regras de acesso."""
        if not self._permitido(url):
            raise BloqueadoPorRobots(f"robots.txt não permite {url}")
        resp = self._tentar(url)
        if resp.status_code >= 400:
            raise PaginaRecusada(f"HTTP {resp.status_code} em {url}")
        return resp.content

    def baixar(self, url: str, seguir_meta_refresh: bool = True) -> Resposta:
        if not self._permitido(url):
            raise BloqueadoPorRobots(f"robots.txt não permite {url}")
        resp = self._tentar(url)
        if resp.status_code >= 400:
            raise PaginaRecusada(f"HTTP {resp.status_code} em {url}")
        _ajustar_codificacao(resp)
        resposta = Resposta(str(resp.url), resp.status_code, resp.text, resp.extensions["segundos_radar"])
        if seguir_meta_refresh:
            destino = meta_refresh(resposta.texto)
            if destino:
                return self.baixar(urljoin(resposta.url, destino), seguir_meta_refresh=False)
        return resposta


def _ajustar_codificacao(resp: httpx.Response) -> None:
    """Sem charset no cabeçalho, usa o <meta charset> da página (senão, UTF-8).

    Sites antigos declaram ISO-8859-1 só dentro do HTML; ler como UTF-8 trocaria
    os acentos.
    """
    if "charset" in resp.headers.get("content-type", "").lower():
        return
    m = _RE_META_CHARSET.search(resp.content[:4096])
    if m:
        nome = m.group(1).decode("ascii", "ignore").lower()
        try:
            "".encode(nome)
            resp.encoding = nome
            return
        except LookupError:
            pass
    resp.encoding = "utf-8"


def meta_refresh(html: str) -> str | None:
    """Destino de um redirecionamento por <meta http-equiv="refresh">, se houver."""
    m = _RE_META_REFRESH.search(html[:5000])
    return m.group(1) if m else None
