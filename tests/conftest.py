"""Configuração comum dos testes. Testes nunca acessam a internet."""

from __future__ import annotations

import socket
from datetime import datetime
from pathlib import Path

import pytest

from coleta.__main__ import carregar_fontes
from coleta.normalizar import FUSO

FIXTURES = Path(__file__).parent / "fixtures"

# Dia em que as páginas de tests/fixtures foram salvas.
AGORA = datetime(2026, 12, 9, 12, 0, tzinfo=FUSO)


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
def fontes():
    return {f.id: f for f in carregar_fontes()}


def ler_fixture(nome: str) -> str:
    return (FIXTURES / nome).read_text(encoding="utf-8")
