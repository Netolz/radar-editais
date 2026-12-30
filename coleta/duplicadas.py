"""A mesma chamada publicada por mais de uma fonte.

- Igual de verdade (mesma URL canônica, ou mesmo número/ano + mesmo órgão com
  títulos compatíveis): vira um registro só, e a outra fonte aparece em
  "também divulgado por".
- Só parecida (títulos que dizem a mesma coisa e prazo que não contradiz): nada
  é fundido; cada registro aponta para o outro em "também divulgado por".

Registro já publicado nunca é apagado: se as duas publicações já têm página no
site, elas continuam separadas e ligadas uma à outra.
"""

from __future__ import annotations

import re
from collections import defaultdict
from functools import lru_cache
from typing import Iterable

from coleta.modelos import Divulgacao, Edital
from coleta.normalizar import mesmo_numero_mesma_chamada, numero_ano, sem_acento, url_canonica

_SEM_VALOR = {
    "a", "ao", "aos", "as", "com", "da", "das", "de", "do", "dos", "e", "em", "na", "nas", "no",
    "nos", "o", "os", "ou", "para", "pela", "pelo", "por", "um", "uma", "chamada", "chamadas",
    "edital", "publica", "publico", "selecao", "programa", "processo", "rodada", "lancamento",
}  # fmt: skip
# siglas que uma fonte escreve por extenso e a outra não
_SIGLAS = {"fip": ("fundo", "investimento", "participacoes"), "ia": ("inteligencia", "artificial")}
MINIMO_PALAVRAS = 4


@lru_cache(maxsize=None)
def _palavras(titulo: str) -> set[str]:
    palavras: set[str] = set()
    for p in re.findall(r"[a-z0-9]+", sem_acento(titulo).lower()):
        for parte in _SIGLAS.get(p, (p,)):
            if parte in _SEM_VALOR or re.fullmatch(r"20\d\d", parte):
                continue
            palavras.add(parte[:-1] if len(parte) > 4 and parte.endswith("s") else parte)
    return palavras


def _chaves(e: Edital) -> list[tuple]:
    chaves: list[tuple] = [("url", url_canonica(e.url))]
    na = numero_ano(e.titulo)
    if na:
        chaves.append(("numero", sem_acento(e.orgao).lower(), *na))
    return chaves


def iguais(a: Edital, b: Edital) -> bool:
    if url_canonica(a.url) == url_canonica(b.url):
        return True
    em_comum = set(_chaves(a)) & set(_chaves(b))
    return bool(em_comum) and mesmo_numero_mesma_chamada(a, b)


def parecidas(a: Edital, b: Edital) -> bool:
    """O título de uma está contido no da outra, e os prazos não se contradizem."""
    pa, pb = _palavras(a.titulo), _palavras(b.titulo)
    menor = min(pa, pb, key=len)
    if len(menor) < MINIMO_PALAVRAS or not (menor <= pa and menor <= pb):
        return False
    na, nb = numero_ano(a.titulo), numero_ano(b.titulo)
    if na and nb and na != nb:
        return False
    anos_a, anos_b = (set(re.findall(r"\b20\d\d\b", t)) for t in (a.titulo, b.titulo))
    if anos_a and anos_b and not anos_a & anos_b:
        return False  # edições de anos diferentes do mesmo prêmio ou programa
    if a.data_encerramento and b.data_encerramento:
        return a.data_encerramento == b.data_encerramento
    return True


def separar_iguais(
    anteriores: Iterable[Edital], coletados: dict[str, list[Edital]]
) -> tuple[dict[str, list[Edital]], dict[str, list[Edital]]]:
    """Tira da coleta as publicações iguais a um registro de outra fonte.

    Devolve (coleta sem as repetidas, {id do registro que fica: [repetidas]}).
    Quem fica: o registro que já está no arquivo; entre duas novas, a da fonte
    que vem primeiro na coleta (ordem do fontes.yaml).
    """
    publicados = {e.id for e in anteriores}
    indice: dict[tuple, list[Edital]] = defaultdict(list)
    for e in anteriores:
        for c in _chaves(e):
            indice[c].append(e)
    limpos: dict[str, list[Edital]] = {}
    repetidas: dict[str, list[Edital]] = defaultdict(list)
    for fonte_id, editais in coletados.items():
        limpos[fonte_id] = []
        for e in editais:
            dono = None
            if e.id not in publicados:
                candidatos = [x for c in _chaves(e) for x in indice[c]]
                dono = next((x for x in candidatos if x.fonte_id != fonte_id and iguais(x, e)), None)
            if dono is not None:
                repetidas[dono.id].append(e)
                continue
            limpos[fonte_id].append(e)
            for c in _chaves(e):
                indice[c].append(e)
    return limpos, dict(repetidas)


def ligar_fontes(
    editais: list[Edital],
    repetidas: dict[str, list[Edital]],
    fontes_coletadas: Iterable[str],
    nomes: dict[str, str],
) -> list[Edital]:
    """Preenche "também divulgado por" em cada registro.

    Uma ligação fundida de fonte que não foi coletada agora (ou que falhou)
    continua valendo; a de fonte coletada só fica se foi vista de novo.
    """
    coletadas = set(fontes_coletadas)
    ligacoes: dict[str, dict[tuple[str, str], Divulgacao]] = {}
    for e in editais:
        mantidas = [
            d for d in e.tambem_divulgado_por if d.edital_id is None and d.fonte_id not in coletadas
        ]
        ligacoes[e.id] = {(d.fonte_id, d.url): d for d in mantidas}
        for r in repetidas.get(e.id, []):
            d = Divulgacao(fonte_id=r.fonte_id, nome=nomes.get(r.fonte_id, r.fonte_id), url=r.url)
            ligacoes[e.id][(d.fonte_id, d.url)] = d
    # Só compara quem tem chance: mesma chave, ou todas as palavras do título em comum.
    # Todos com todos levava 43 s com 2.000 editais.
    com_chave: dict[tuple, set[int]] = defaultdict(set)
    com_palavra: dict[str, set[int]] = defaultdict(set)
    for i, e in enumerate(editais):
        for c in _chaves(e):
            com_chave[c].add(i)
        for p in _palavras(e.titulo):
            com_palavra[p].add(i)
    for a in editais:
        palavras = [com_palavra[p] for p in _palavras(a.titulo)]
        candidatos = set.intersection(*palavras) if palavras else set()
        for i in candidatos.union(*(com_chave[c] for c in _chaves(a))):
            b = editais[i]
            if a.fonte_id == b.fonte_id or not (iguais(a, b) or parecidas(a, b)):
                continue
            for de, para in ((a, b), (b, a)):
                nome = nomes.get(para.fonte_id, para.orgao)
                d = Divulgacao(fonte_id=para.fonte_id, nome=nome, url=para.url, edital_id=para.id)
                ligacoes[de.id][(d.fonte_id, d.url)] = d
    return [
        e.model_copy(
            update={
                "tambem_divulgado_por": sorted(
                    ligacoes[e.id].values(), key=lambda d: (d.fonte_id, d.url)
                )
            }
        )
        for e in editais
    ]
