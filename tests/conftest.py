"""Configuração comum dos testes. Testes nunca acessam a internet."""

from __future__ import annotations

import socket
from datetime import datetime
from pathlib import Path

import httpx
import pytest

from coleta.__main__ import carregar_fontes
from coleta.normalizar import FUSO
from coleta.rede import Rede

FIXTURES = Path(__file__).parent / "fixtures"

# Dia em que as páginas de tests/fixtures foram salvas.
AGORA = datetime(2026, 12, 9, 12, 0, tzinfo=FUSO)
AGORA_FASE_2 = datetime(2026, 12, 30, 12, 0, tzinfo=FUSO)  # fixtures ..._2026-12-30


@pytest.fixture(autouse=True)
def _sem_internet(monkeypatch):
    def bloqueado(*_args, **_kwargs):
        raise RuntimeError("teste tentou acessar a internet")

    monkeypatch.setattr(socket.socket, "connect", bloqueado)
    monkeypatch.setattr(socket, "create_connection", bloqueado)


@pytest.fixture
def agora() -> datetime:
    return AGORA


@pytest.fixture
def dia30() -> datetime:
    return AGORA_FASE_2


@pytest.fixture
def fontes():
    return {f.id: f for f in carregar_fontes()}


def ler_fixture(nome: str) -> str:
    return (FIXTURES / nome).read_text(encoding="utf-8")


def rede_falsa(paginas: dict[str, str | bytes], pedidos: list[str] | None = None) -> Rede:
    """Rede que responde com as fixtures, sem sair do computador."""

    def responder(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if pedidos is not None:
            pedidos.append(url)
        if url not in paginas:
            return httpx.Response(404, text="não encontrado")
        corpo = paginas[url]
        return httpx.Response(200, content=corpo) if isinstance(corpo, bytes) else httpx.Response(200, text=corpo)

    return Rede(transporte=httpx.MockTransport(responder), dormir=lambda _s: None, respeitar_robots=False)
