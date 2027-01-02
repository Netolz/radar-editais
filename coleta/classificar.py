"""Classificação por palavras-chave: temas, público-alvo, tipo de apoio e UF.

Palavra no título vale sempre. No resumo, um tema só entra com duas palavras
diferentes (ou quando o título não disse nada), porque resumos citam muita coisa
de passagem. O que a fonte informa em campo próprio tem preferência sobre isto.
"""

from __future__ import annotations

import re
import unicodedata

TEMAS = {
    "agro": r"\bagro|\bagric|agropecuar|pecuari|\brura(?:l|is)\b|\balimentos?\b|aliment(?:ar|acao)|assentament|aquicultur|\bpesca\b|fundiari",
    "socioambiental": r"socioambient|bioeconom|sociobio|biodivers|\bbiota\b|recicla|catador|residuos|economia circular|florest|restauracao (?:ecolog|flores|produt)|meio ambiente|\bambienta(?:l|is)\b|saneamento|recursos hidricos|amazoni|cerrado|caatinga|sustentav|sustentabil",
    "clima": r"climati|\bclima\b|descarboniz|carbono|efeito estufa|desastre|transicao energetica|transicao sustentavel",
    "cti": r"\bpesquisa|cientific|\bciencias?\b|tecnolog|\binova|startup|semicondutor|inteligencia artificial|pos-graduac|\bicts?\b|laborator|\bcpsi\b",
    "saude": r"\bsaude\b|\bsus\b|\bclinic|hospita|farmac|biomedic|\bdoenca|vacina|nutric|\bmedic",
    "social": r"inclusao|periferi|vulnerab|assistencia social|direitos humanos|igualdade|\bmulher|indigena|quilombola|economia solidaria|emprego e renda|cooperativas populares|cooperativas? de (?:reciclagem|catador)|deficiencia|juventude|agricultura familiar|(?<!ciencias )(?<!naturais e )(?<!humanas e )\bsocia(?:l|is)\b|desenvolvimento regional",
    "cultura": r"\bcultur|bibliotec|\bmuseu|audiovisual|patrimonio (?:cultural|historico)|artistic|literar|\blivros?\b|linguistic",
    "energia": r"\benerg|hidrogenio|petroleo|\bgas natural|combustive|biorrefin|\beolic|\bsolar\b|petrobras",
    "educacao": r"\beducac|\bprofessor|\bensino\b|licenciatur|\bescola|docente|pos-graduac|doutorado|mestrado|\btese\b",
    "infraestrutura": r"infra-?estrutura|\bobras?\b|\bbarrage|paviment|\bestradas?\b|saneamento|habitac|\btelecom|mobilidade urbana|logistica",
    "seguranca": r"seguranca publica|crime organizado|\bpenal\b|penitenci|\bdrogas\b|\bdefesa\b(?! (?:de|da) (?:tese|dissert))|territorio seguro",
}

PUBLICOS = {
    "ICT": r"\bicts?\b|instituic(?:ao|oes) (?:cientific|de ciencia|de ensino|de pesquisa)|universidad|unidades? de pesquisa|unidades? embrapii|centros? de competencia|grupos? de pesquisa|institutos federais|programas? de pos-graduacao|\bcursos? novos?\b|\bppgs?\b|\bies\b",
    "empresa": r"\bempresas?\b|subvencao economica",
    "MPE/startup": r"startup|microempres|pequenas? (?:e medias )?empresas?|\bmpes?\b|\bmei\b|\bpipe\b|incubadora|empreende",
    "OSC": r"organizac(?:ao|oes) da sociedade civil|\boscs?\b|(?<!privadas )(?<!privada )sem fins lucrativos|terceiro setor|\bongs?\b|bibliotecas? comunitarias?|pontos? de cultura",
    "cooperativa": r"cooperativas?\b",
    "pesquisador": r"\bpesquisador|\bcientistas?\b|\bdocentes?\b|jovens doutores|pos-doutora|professor(?:es)? visitante|\bcatedras?\b|projetos? de pesquisa|pesquisas? conjunt|produtividade em pesquisa|bolsas? de produtividade",
    "professor": r"\bprofessores (?:no cern|d[ae]s? (?:educacao basica|escolas?|rede)|que lecionam)",
    "município": r"\bmunicipi|\bprefeitura|administracao publica municipal",
    "estado": r"administracao publica estadual|governos? estadua|secretarias? (?:de estado|estadua)|fundac(?:ao|oes) estadua(?:l|is) de amparo|\bfaps\b",
    "estudante": r"\bestudantes?\b|\bdiscentes?\b|licenciand|graduand|mestrand|doutorand|sanduiche|\blicenciaturas?\b|iniciacao cientifica|\bex-bolsistas\b|intercambios? (?:de curta duracao|academic|estudantil|de estudantes)|mobilidade (?:academica|estudantil)",
    "fundo de investimento": r"\bfips?\b|fundos? de investimento|selecao de gestor",
}

TIPOS_APOIO = {
    "não reembolsável": r"subvencao|nao[- ]reembolsave|\bauxilio|apoio financeiro|\bfomento\b|recursos? do fndct",
    "crédito": r"\bcredito\b|(?<!nao )(?<!nao-)\breembolsave",
    "bolsa": r"\bbolsas?\b|\bbolsistas?\b",
    "prêmio": r"\bpremios?\b|premiac",
    "investimento": r"\bfips?\b|fundos? de investimento|venture capital|capital semente",
    "contratação de inovação": r"\bcpsi\b|contratacao de (?:teste|solucao|desenvolvimento de solucao)|encomenda tecnologica",
}

REGIOES = {
    "norte": ["AC", "AM", "AP", "PA", "RO", "RR", "TO"],
    "nordeste": ["AL", "BA", "CE", "MA", "PB", "PE", "PI", "RN", "SE"],
    "centro-oeste": ["DF", "GO", "MS", "MT"],
    "sudeste": ["ES", "MG", "RJ", "SP"],
    "sul": ["PR", "RS", "SC"],
}
AMAZONIA_LEGAL = ["AC", "AM", "AP", "MA", "MT", "PA", "RO", "RR", "TO"]
UFS = sorted({uf for lista in REGIOES.values() for uf in lista})

_RE = {
    grupo: {nome: re.compile(padrao) for nome, padrao in tabela.items()}
    for grupo, tabela in (("temas", TEMAS), ("publicos", PUBLICOS), ("tipos", TIPOS_APOIO))
}


def _normal(texto: str | None) -> str:
    decomposto = unicodedata.normalize("NFKD", texto or "")
    limpo = "".join(c for c in decomposto if not unicodedata.combining(c)).lower()
    return " ".join(limpo.split())


def _achados(grupo: str, texto: str) -> dict[str, set[str]]:
    return {
        nome: {m.group(0) for m in regex.finditer(texto)}
        for nome, regex in _RE[grupo].items()
        if regex.search(texto)
    }


def classificar_temas(titulo: str, texto: str | None = None) -> list[str]:
    no_titulo = _achados("temas", _normal(titulo))
    no_texto = _achados("temas", _normal(texto))
    minimo = 2 if no_titulo else 1
    return [
        t for t in TEMAS if t in no_titulo or len(no_texto.get(t, ())) >= minimo
    ]


def classificar_publico(titulo: str, texto: str | None = None) -> list[str]:
    achados = _achados("publicos", _normal(f"{titulo} . {texto or ''}"))
    if re.search(PUBLICOS["fundo de investimento"], _normal(titulo)):
        # quem se candidata é o gestor do fundo; as startups só recebem depois
        return ["fundo de investimento"]
    return [p for p in PUBLICOS if p in achados]


def classificar_tipo_apoio(titulo: str, texto: str | None = None) -> list[str]:
    no_titulo = _achados("tipos", _normal(titulo))
    achados = no_titulo or _achados("tipos", _normal(texto))
    return [t for t in TIPOS_APOIO if t in achados]


def abrangencia_no_titulo(titulo: str) -> list[str] | None:
    """UFs ditas no título ("Região Nordeste", "Amazônia Legal"); None se não disser."""
    normal = _normal(titulo)
    if "amazonia legal" in normal:
        return list(AMAZONIA_LEGAL)
    ufs = [
        uf
        for regiao, lista in REGIOES.items()
        if re.search(rf"\bregi(?:ao|oes) {regiao}\b", normal)
        for uf in lista
    ]
    return sorted(ufs) or None


def resumir_ufs(ufs: set[str]) -> list[str]:
    """Todas as UFs (ou quase) viram "nacional"; senão, a lista delas."""
    validas = {uf for uf in ufs if uf in UFS}
    return ["nacional"] if not validas or len(validas) >= 26 else sorted(validas)
