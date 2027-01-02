"""Linha de comando do radar.

    python -m coleta rodar --fonte cnpq
    python -m coleta rodar --todas
    python -m coleta rodar --agenda auto
    python -m coleta testar-acesso
    python -m coleta portao --antes PASTA --avisos ARQUIVO
    python -m coleta avisar ARQUIVO

Só este módulo grava os arquivos de data/.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

import yaml

from coleta.coletores import COLETORES, Coletor, coletor_de
from coleta.coletores.base import ErroColeta, ler_html, tem_marcador
from coleta.duplicadas import ligar_fontes, separar_iguais
from coleta.modelos import Edital, Fonte
from coleta.normalizar import (
    FUSO,
    LIMITE_AUSENCIAS,
    agora_sp,
    limpar_espacos,
    mesclar,
    remover_duplicadas,
    sumidos,
)
from coleta.portao import conferir, montar_avisos, sincronizar_issues
from coleta.rede import ErroRede, Rede

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO_FONTES = RAIZ / "fontes.yaml"
PASTA_DADOS = RAIZ / "data"


# ---------------------------------------------------------------- arquivos


def carregar_fontes(caminho: Path = ARQUIVO_FONTES) -> list[Fonte]:
    with open(caminho, encoding="utf-8") as arq:
        return [Fonte(**item) for item in yaml.safe_load(arq) or []]


def ler_json(caminho: Path, padrao: dict) -> dict:
    if not caminho.exists():
        return padrao
    with open(caminho, encoding="utf-8") as arq:
        return json.load(arq)


def gravar_json(caminho: Path, dados: dict) -> None:
    """Grava num arquivo temporário e troca no fim: nunca deixa JSON pela metade."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_suffix(caminho.suffix + ".tmp")
    with open(temporario, "w", encoding="utf-8", newline="\n") as arq:
        json.dump(dados, arq, ensure_ascii=False, indent=2)
        arq.write("\n")
    os.replace(temporario, caminho)


def ler_editais(pasta: Path) -> list[Edital]:
    dados = ler_json(pasta / "editais.json", {"editais": []})
    return [Edital(**e) for e in dados.get("editais", [])]


# ---------------------------------------------------------------- execução


@dataclass
class Resultado:
    fonte_id: str
    ok: bool
    itens: int = 0
    situacao: str = "ok"
    mensagem: str | None = None


@dataclass
class Relatorio:
    resultados: list[Resultado] = field(default_factory=list)
    editais: list[Edital] = field(default_factory=list)


def _assinatura(editais: list[Edital]) -> str:
    texto = "|".join(sorted(e.hash_conteudo for e in editais))
    return hashlib.sha256(texto.encode()).hexdigest()[:16]


def _registrar_saude(
    anterior: dict, fonte: Fonte, resultado: Resultado, editais: list[Edital], agora: datetime
) -> dict:
    registro = dict(anterior)
    registro.update(
        {
            "nome": fonte.nome,
            "prioridade": fonte.prioridade,
            "url": fonte.urls[0],
            "url_institucional": fonte.url_institucional,
            "ultima_tentativa": agora.isoformat(),
            "situacao": resultado.situacao,
            "mensagem": resultado.mensagem,
        }
    )
    registro.setdefault("ultima_coleta_ok", None)
    registro.setdefault("itens", 0)
    registro.setdefault("conteudo_mudou_em", None)
    registro["falhas_seguidas"] = 0 if resultado.situacao != "falha" else anterior.get("falhas_seguidas", 0) + 1
    registro["zeradas_seguidas"] = 0 if resultado.situacao != "zerada" else anterior.get("zeradas_seguidas", 0) + 1
    registro["incompletas_seguidas"] = (
        0 if resultado.situacao != "incompleta" else anterior.get("incompletas_seguidas", 0) + 1
    )
    # falha e zerada alternadas também são problema seguido (issue no portao.py)
    registro["problemas_seguidos"] = 0 if resultado.ok else anterior.get("problemas_seguidos", 0) + 1
    # Prova dos "3 dias seguidos sem erro": início da sequência atual de coletas boas.
    # Mais de 2 dias sem coletar quebra a sequência, porque ninguém testou a fonte.
    ultima_ok = anterior.get("ultima_coleta_ok")
    em_dia = ultima_ok and agora - datetime.fromisoformat(ultima_ok) <= timedelta(days=2)
    if not resultado.ok:
        registro["sem_falha_desde"] = None
    elif not (em_dia and anterior.get("sem_falha_desde")):
        registro["sem_falha_desde"] = agora.isoformat()
    if resultado.ok:
        assinatura = _assinatura(editais)
        if assinatura != anterior.get("assinatura"):
            registro["conteudo_mudou_em"] = agora.isoformat()
        registro.update(
            {"ultima_coleta_ok": agora.isoformat(), "itens": resultado.itens, "assinatura": assinatura}
        )
    if registro["conteudo_mudou_em"]:
        mudou = datetime.fromisoformat(registro["conteudo_mudou_em"])
        registro["dias_sem_mudanca"] = (agora.date() - mudou.astimezone(FUSO).date()).days
    return registro


def executar(
    fontes: list[Fonte],
    rede: Rede,
    pasta: Path,
    agora: datetime,
    coletores: dict[str, Coletor] = COLETORES,
) -> Relatorio:
    """Coleta as fontes, junta com os dados anteriores e grava data/*.json.

    Uma fonte com erro nunca derruba as outras: o erro vai para
    saude_fontes.json e a execução segue.
    """
    anteriores = ler_editais(pasta)
    saude = ler_json(pasta / "saude_fontes.json", {"fontes": {}})
    saude_fontes: dict = saude.setdefault("fontes", {})
    relatorio = Relatorio()
    coletados: dict[str, list[Edital]] = {}

    for fonte in fontes:
        anterior = saude_fontes.get(fonte.id, {})
        editais: list[Edital] = []
        try:
            coletar = coletor_de(fonte, coletores)
            if coletar is None:
                raise ErroColeta(f"a fonte {fonte.id} ainda não tem coletor")
            editais = remover_duplicadas(coletar(fonte, rede, agora))
            # Zero itens é alarme. Mas fonte de até 3 editais esvazia de verdade: na quarta
            # coleta zerada seguida (com o marcador na página), vale como vazia; senão o
            # último edital dela ficaria aberto no site para sempre.
            esvaziou = (
                anterior.get("itens", 0) <= 3
                and anterior.get("zeradas_seguidas", 0) >= LIMITE_AUSENCIAS - 1
            )
            # O mesmo para a lista que vem pela metade: sem isto, em 2 dias o resto viraria
            # "retirado da fonte" sem aviso. Na quarta vez seguida, a fonte mudou mesmo.
            faltam, valiam = sumidos(anteriores, fonte.id, editais, agora.date())
            pela_metade = (
                len(faltam) > max(3, len(valiam) / 2)
                and anterior.get("incompletas_seguidas", 0) < LIMITE_AUSENCIAS - 1
            )
            if not editais and anterior.get("itens", 0) > 0 and not esvaziou:
                resultado = Resultado(
                    fonte.id,
                    ok=False,
                    situacao="zerada",
                    mensagem=f"zero editais; a coleta anterior trouxe {anterior['itens']}",
                )
            elif editais and pela_metade:
                resultado = Resultado(
                    fonte.id,
                    ok=False,
                    situacao="incompleta",
                    mensagem=f"{len(faltam)} de {len(valiam)} editais em aberto sumiram da lista de uma vez",
                )
            else:
                resultado = Resultado(fonte.id, ok=True, itens=len(editais))
                coletados[fonte.id] = editais
        except Exception as erro:  # noqa: BLE001 - uma fonte não derruba as outras
            resultado = Resultado(
                fonte.id, ok=False, situacao="falha", mensagem=f"{type(erro).__name__}: {erro}"
            )
        saude_fontes[fonte.id] = _registrar_saude(anterior, fonte, resultado, editais, agora)
        relatorio.resultados.append(resultado)

    coletados, repetidas = separar_iguais(anteriores, coletados)
    editais = mesclar(anteriores, coletados, agora, vistos_em_outra_fonte=set(repetidas))
    nomes = {f.id: f.nome for f in fontes}
    nomes.update({i: s["nome"] for i, s in saude_fontes.items() if s.get("nome")})
    relatorio.editais = ligar_fontes(editais, repetidas, coletados, nomes)
    gravar_json(
        pasta / "editais.json",
        {
            "atualizado_em": agora.isoformat(),
            "total": len(relatorio.editais),
            "editais": [e.model_dump(mode="json") for e in relatorio.editais],
        },
    )
    saude["atualizado_em"] = agora.isoformat()
    saude["fontes"] = dict(sorted(saude_fontes.items()))
    gravar_json(pasta / "saude_fontes.json", saude)
    return relatorio


def escolher_fontes(
    fontes: list[Fonte], args: argparse.Namespace, saude: dict, agora: datetime
) -> list[Fonte]:
    com_coletor = [f for f in fontes if coletor_de(f)]
    if args.fonte:
        escolhidas = [f for f in fontes if f.id == args.fonte]
        if not escolhidas:
            raise SystemExit(f"fonte '{args.fonte}' não está no fontes.yaml")
        if coletor_de(escolhidas[0]) is None:
            raise SystemExit(f"a fonte '{args.fonte}' ainda não tem coletor")
        return escolhidas
    if args.todas:
        return com_coletor
    # agenda auto: A sempre; B na primeira execução do dia; C às segundas
    hoje = agora.date()

    def coletou_hoje(fonte: Fonte) -> bool:
        ok = saude.get("fontes", {}).get(fonte.id, {}).get("ultima_coleta_ok")
        return bool(ok) and datetime.fromisoformat(ok).astimezone(FUSO).date() == hoje

    escolhidas = []
    for f in com_coletor:
        if f.prioridade == "A":
            escolhidas.append(f)
        elif f.prioridade == "B" and not coletou_hoje(f):
            escolhidas.append(f)
        elif f.prioridade == "C" and agora.weekday() == 0 and not coletou_hoje(f):
            escolhidas.append(f)
    return escolhidas


def comando_rodar(args: argparse.Namespace) -> int:
    agora = agora_sp()
    pasta = Path(args.dados)
    fontes = escolher_fontes(
        carregar_fontes(), args, ler_json(pasta / "saude_fontes.json", {}), agora
    )
    if not fontes:
        print("Nenhuma fonte para coletar agora.")
        return 0
    with Rede() as rede:
        relatorio = executar(fontes, rede, pasta, agora)
    for r in relatorio.resultados:
        if r.ok:
            print(f"{r.fonte_id}: {r.itens} editais coletados")
        else:
            print(f"{r.fonte_id}: {r.situacao.upper()} - {r.mensagem}")
    contagem = Counter(e.status for e in relatorio.editais)
    print(f"Total no arquivo: {len(relatorio.editais)} editais " + str(dict(contagem)))
    problemas = [r for r in relatorio.resultados if not r.ok]
    if problemas:
        print(f"ATENÇÃO: {len(problemas)} fonte(s) com problema; detalhes em data/saude_fontes.json")
    # Fonte com problema não é erro do comando: os dados das outras fontes e o
    # registro da falha precisam seguir para o portão de qualidade e o commit
    # (regra 2). Com --estrito, sai com 1 (útil para conferir à mão).
    return 1 if problemas and args.estrito else 0


# ---------------------------------------------------------------- portão e avisos


def comando_portao(args: argparse.Namespace) -> int:
    """Se a coleta nova não passar, devolve os editais anteriores; a saúde nova fica."""
    antes, pasta = Path(args.antes), Path(args.dados)
    motivos = conferir(
        ler_editais(antes),
        ler_json(pasta / "editais.json", {"editais": []}),
        agora_sp().date(),
        args.aceitar_queda,
    )
    if motivos:
        shutil.copy(antes / "editais.json", pasta / "editais.json")
        print("COLETA NÃO PUBLICADA: " + "; ".join(motivos))
    else:
        print("Portão de qualidade: coleta aprovada.")
    saude = ler_json(pasta / "saude_fontes.json", {})
    gravar_json(Path(args.avisos), montar_avisos(motivos, carregar_fontes(), saude))
    return 0


def comando_avisar(args: argparse.Namespace) -> int:
    # sem ler_json: arquivo que falta tem de dar erro, não fechar todas as issues
    sincronizar_issues(json.loads(Path(args.avisos).read_text(encoding="utf-8")))
    return 0


# ---------------------------------------------------------------- teste de acesso


def _titulo_pagina(html: str) -> str:
    """Título da página que voltou: ajuda a ver página de bloqueio com código 200."""
    no = ler_html(html).css_first("title")
    titulo = limpar_espacos(no.text()) if no else ""
    return (titulo[:80] or "(sem título)").replace("|", "/")


def comando_testar_acesso(args: argparse.Namespace) -> int:
    """Baixa a URL de cada fonte A e mostra código HTTP, tempo e marcador."""
    fontes = [f for f in carregar_fontes() if args.todas_prioridades or f.prioridade == "A"]
    linhas = [
        "| Fonte | URL | HTTP | Tempo | Marcador | Título da página |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    with Rede() as rede:
        for fonte in fontes:
            for url in fonte.urls:
                try:
                    resp = rede.baixar(url)
                    if not fonte.marcador_definido:
                        marcador = "a definir"
                    else:
                        presente = tem_marcador(resp.texto, fonte.marcador_de(url))
                        marcador = "presente" if presente else "AUSENTE"
                    titulo = _titulo_pagina(resp.texto)
                    linha = f"| {fonte.id} | {url} | {resp.status} | {resp.segundos:.2f} s | {marcador} | {titulo} |"
                except ErroRede as erro:
                    linha = f"| {fonte.id} | {url} | erro | - | {erro} | - |"
                print(linha, flush=True)
                linhas.append(linha)
    resumo = os.environ.get("GITHUB_STEP_SUMMARY")
    if resumo:
        with open(resumo, "a", encoding="utf-8") as arq:
            arq.write("## Teste de acesso às fontes\n\n" + "\n".join(linhas) + "\n")
    return 0


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="python -m coleta", description="Radar de Editais")
    sub = parser.add_subparsers(dest="comando", required=True)

    rodar = sub.add_parser("rodar", help="coleta as fontes e grava data/*.json")
    grupo = rodar.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--fonte", help="id de uma fonte do fontes.yaml")
    grupo.add_argument("--todas", action="store_true", help="todas as fontes com coletor")
    grupo.add_argument("--agenda", choices=["auto"], help="A sempre, B 1x/dia, C às segundas")
    rodar.add_argument("--dados", default=str(PASTA_DADOS), help="pasta dos JSON (padrão: data/)")
    rodar.add_argument(
        "--estrito", action="store_true", help="sai com código 1 se alguma fonte falhar"
    )
    rodar.set_defaults(func=comando_rodar)

    teste = sub.add_parser("testar-acesso", help="confere se as fontes A respondem")
    teste.add_argument("--todas-prioridades", action="store_true")
    teste.set_defaults(func=comando_testar_acesso)

    portao = sub.add_parser("portao", help="confere a coleta nova antes do commit")
    portao.add_argument("--antes", required=True, help="cópia da pasta data/ feita antes da coleta")
    portao.add_argument("--avisos", required=True, help="arquivo que recebe as issues a abrir")
    portao.add_argument("--dados", default=str(PASTA_DADOS), help="pasta dos JSON (padrão: data/)")
    portao.add_argument(
        "--aceitar-queda", action="store_true", help="publica mesmo com queda nos abertos"
    )
    portao.set_defaults(func=comando_portao)

    avisar = sub.add_parser("avisar", help="abre e fecha as issues do portão (usa o gh)")
    avisar.add_argument("avisos", help="arquivo gravado pelo comando portao")
    avisar.set_defaults(func=comando_avisar)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
