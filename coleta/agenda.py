"""Está na hora de coletar? O radar.yml pergunta a cada disparo agendado.

O GitHub atrasa o agendamento em horas (o das 7h17 rodou às 14h54 em 31/12/2026 e
às 15h12 em 01/01/2027) e pode pular um horário. Por isso o workflow dispara a cada
2 horas, e só o primeiro disparo depois das 5h e o primeiro depois das 15h coletam.
Se uma execução cair antes de gravar, o disparo seguinte tenta de novo.

    python3 -m coleta.agenda data/saude_fontes.json   ->   coletar=sim | coletar=nao

Só biblioteca padrão: roda antes de instalar as dependências.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

FUSO = ZoneInfo("America/Sao_Paulo")
MARCOS = (time(5), time(15))  # horário de Brasília


def na_hora(ultima: datetime, agora: datetime) -> bool:
    """A última coleta é anterior ao marco mais recente?"""
    agora = agora.astimezone(FUSO)
    dias = (agora.date() - timedelta(days=1), agora.date())
    marcos = [datetime.combine(dia, hora, FUSO) for dia in dias for hora in MARCOS]
    return ultima < max(m for m in marcos if m <= agora)


def main(argv: list[str]) -> None:
    try:
        ultima = datetime.fromisoformat(json.loads(Path(argv[0]).read_text(encoding="utf-8"))["atualizado_em"])
    except (OSError, ValueError, KeyError, TypeError):
        ultima = None  # primeira coleta, ou arquivo ilegível: a coleta decide o que fazer
    print("coletar=sim" if ultima is None or na_hora(ultima, datetime.now(FUSO)) else "coletar=nao")


if __name__ == "__main__":
    main(sys.argv[1:])
