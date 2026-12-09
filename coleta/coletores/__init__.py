"""Registro dos coletores: id da fonte no fontes.yaml -> função coletar."""

from __future__ import annotations

from datetime import datetime
from typing import Callable

from coleta.coletores import cnpq, fapesp
from coleta.modelos import Edital, Fonte
from coleta.rede import Rede

Coletor = Callable[[Fonte, Rede, datetime], list[Edital]]

COLETORES: dict[str, Coletor] = {
    "cnpq": cnpq.coletar,
    "fapesp": fapesp.coletar,
}
