"""Portão de qualidade: decide se a coleta nova vai para o site e o que vira issue.

Roda no GitHub Actions entre a coleta e o commit (.github/workflows/radar.yml).
"""

from __future__ import annotations

import json
import subprocess
from collections.abc import Callable
from datetime import date

from pydantic import ValidationError

from coleta.modelos import Edital, Fonte
from coleta.normalizar import recalcular_status

QUEDA_MAXIMA = 40  # % dos abertos; acima disso, a coleta não é publicada
PROBLEMAS_PARA_AVISAR = 2  # coletas seguidas com problema na mesma fonte
ETIQUETA = "robo"  # só issue com esta etiqueta é aberta ou fechada pelo robô


def _abertos(editais: list[Edital], hoje: date) -> int:
    return sum(recalcular_status(e, hoje).status in ("aberto", "encerrando") for e in editais)


def conferir(antes: list[Edital], dados: dict, hoje: date, aceitar_queda: bool = False) -> list[str]:
    """Motivos para não publicar `dados` (o editais.json novo); lista vazia = pode publicar.

    A coleta anterior é recalculada para hoje: quem venceu pela data não é queda.
    """
    depois, invalidos = [], []
    for item in dados["editais"]:
        try:
            depois.append(Edital(**item))
        except ValidationError as erro:
            campos = ", ".join(sorted({str(e["loc"][0]) for e in erro.errors() if e["loc"]}))
            invalidos.append(f"{item.get('id')} ({campos})")
    if invalidos:
        # um só já basta: a próxima coleta não conseguiria reler o arquivo
        return [
            f"{len(invalidos)} de {len(dados['editais'])} editais com campo obrigatório vazio "
            f"ou inválido, por exemplo: {'; '.join(invalidos[:5])}"
        ]
    havia, ha = _abertos(antes, hoje), _abertos(depois, hoje)
    if not aceitar_queda and (havia - ha) * 100 > havia * QUEDA_MAXIMA:
        return [
            f"os editais abertos caíram de {havia} para {ha}, mais de {QUEDA_MAXIMA}% "
            "(sem contar os que venceram pela data)"
        ]
    return []


def montar_avisos(motivos: list[str], fontes: list[Fonte], saude: dict) -> dict[str, str]:
    """Issues que devem estar abertas agora: {título: texto}."""
    avisos = {}
    if motivos:
        avisos["Portão de qualidade: coleta não publicada"] = (
            "A última coleta não foi publicada; o site continua com os dados anteriores.\n\n"
            + "\n".join(f"- {m}" for m in motivos)
            + "\n\nSe a queda for verdadeira, rode o workflow Radar à mão com a opção "
            "`aceitar_queda`. Esta issue se fecha sozinha quando uma coleta passar."
        )
    for fonte in fontes:
        s = saude.get("fontes", {}).get(fonte.id, {})
        seguidas = s.get("problemas_seguidos", 0)
        if seguidas >= PROBLEMAS_PARA_AVISAR:
            avisos[f"Fonte com problema: {fonte.nome}"] = (
                f"A fonte `{fonte.id}` está há {seguidas} coletas seguidas com problema "
                f"(situação: {s['situacao']}).\n\n```\n{s['mensagem']}\n```\n\n"
                f"Última coleta boa: {s['ultima_coleta_ok'] or 'nenhuma'}. As outras fontes seguem "
                "normais, e os editais desta continuam no site. Esta issue se fecha sozinha quando "
                "a fonte voltar."
            )
    return avisos


def _gh(*args: str) -> str:
    return subprocess.run(
        ["gh", *args], check=True, stdout=subprocess.PIPE, text=True, encoding="utf-8"
    ).stdout


def sincronizar_issues(avisos: dict[str, str], gh: Callable[..., str] = _gh) -> None:
    """Abre as issues que faltam e fecha as que se resolveram.

    Fechar importa: com a issue antiga aberta, uma falha nova não avisaria ninguém.
    """
    lista = gh(
        "issue", "list", "--label", ETIQUETA, "--state", "open", "--limit", "500", "--json", "number,title"
    )
    abertas = {i["title"]: i["number"] for i in json.loads(lista)}
    novas = [t for t in avisos if t not in abertas]
    if novas:
        gh("label", "create", ETIQUETA, "--force", "--description", "Aberta e fechada pelo robô de coleta")
    for titulo in novas:
        gh("issue", "create", "--title", titulo, "--body", avisos[titulo], "--label", ETIQUETA)
        print(f"issue aberta: {titulo}")
    for titulo, numero in abertas.items():
        if titulo not in avisos:
            gh("issue", "close", str(numero), "--comment", "Resolvido na última coleta.")
            print(f"issue fechada: {titulo}")
