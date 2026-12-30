"""Registro dos coletores.

COLETORES: id da fonte no fontes.yaml -> função coletar (feitos sob medida).
POR_TIPO: tipo da fonte -> coletor genérico, usado quando não há um sob medida.
"""

from __future__ import annotations

from datetime import datetime
from typing import Callable

from coleta.coletores import bndes, cnpq, fapesp, finep, transferegov
from coleta.coletores.genericos import govbr, rss
from coleta.modelos import Edital, Fonte
from coleta.rede import Rede

Coletor = Callable[[Fonte, Rede, datetime], list[Edital]]

COLETORES: dict[str, Coletor] = {
    "bndes": bndes.coletar,
    "cnpq": cnpq.coletar,
    "fapesp": fapesp.coletar,
    "finep": finep.coletar,
    "transferegov": transferegov.coletar,
}

POR_TIPO: dict[str, Coletor] = {
    "govbr": govbr.coletar,
    "rss": rss.coletar,
}


def coletor_de(fonte: Fonte, coletores: dict[str, Coletor] = COLETORES) -> Coletor | None:
    """O coletor da fonte; None enquanto ela não tem coletor ou marcador."""
    if not fonte.marcador_definido:
        return None
    return coletores.get(fonte.id) or POR_TIPO.get(fonte.tipo)
