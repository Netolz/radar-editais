"""Classificação por palavras-chave. Cada caso é um edital real que já saiu errado."""

import pytest

from coleta.classificar import (
    abrangencia_no_titulo,
    classificar_publico,
    classificar_temas,
    classificar_tipo_apoio,
    resumir_ufs,
)
from coleta.normalizar import criar_edital


@pytest.mark.parametrize(
    "titulo, texto, temas",
    [
        ("Cadeias Socioprodutivas da Agricultura Familiar", None, ["agro", "social"]),
        ("Pesquisa Não Clínica e Clínica Estratégica para o SUS", None, ["cti", "saude"]),
        ("Construção da Barragem Atalaia no Estado do Piauí", None, ["infraestrutura"]),
        ("Programa de Agricultura", None, ["agro"]),  # não é "cultura"
        # com tema no título, uma palavra solta no texto não basta
        ("Edital de Bibliotecas", "Prevê ações de saúde.", ["cultura"]),
        ("Edital de Bibliotecas", "Prevê ações de saúde nos hospitais.", ["saude", "cultura"]),
        # sem tema no título, o texto decide
        ("Edital nº 3/2026", "Prevê ações de saúde.", ["saude"]),
    ],
)
def test_temas(titulo, texto, temas):
    assert classificar_temas(titulo, texto) == temas


@pytest.mark.parametrize(
    "titulo, texto, publico",
    [
        ("Seleção de Gestor para o FIP Startups", "Para empresas nascentes.", ["fundo de investimento"]),
        ("Chamada", "ICTs públicas ou privadas sem fins lucrativos", ["ICT"]),
        ("Chamada", "Entidades sem fins lucrativos", ["OSC"]),
        ("Cursos em biodiversidade", "por meio do intercâmbio e da transferência de conhecimentos", []),
        ("Chamada", "intercâmbio acadêmico entre universidades", ["ICT", "estudante"]),
        ("Rede da Amazônia Legal", "Fundação Estadual de Amparo à Pesquisa (FAP)", ["estado"]),
    ],
)
def test_publico(titulo, texto, publico):
    assert classificar_publico(titulo, texto) == publico


def test_tipo_de_apoio_distingue_reembolsavel():
    assert classificar_tipo_apoio("Recursos não reembolsáveis") == ["não reembolsável"]
    assert classificar_tipo_apoio("Linha para operações reembolsáveis") == ["crédito"]


def test_abrangencia():
    assert abrangencia_no_titulo("Rede de Pesquisa da Região Sul") == ["PR", "RS", "SC"]
    assert "MA" in abrangencia_no_titulo("Rede da Amazônia Legal")
    assert abrangencia_no_titulo("Chamada nº 3/2026") is None
    assert resumir_ufs({"SP", "MG", "XX"}) == ["MG", "SP"]
    assert resumir_ufs(set()) == ["nacional"]


def test_ordem_do_publico(fontes, dia30):
    def publico(fonte, titulo, texto=None, **campos):
        e = criar_edital(
            fonte=fontes[fonte],
            agora=dia30,
            id=f"{fonte}-1",
            titulo=titulo,
            url="https://exemplo.gov.br/1",
            texto_classificacao=texto,
            **campos,
        )
        return e.publico_alvo

    # o que a fonte informa em campo próprio vale mais que tudo
    assert publico("cnpq", "Chamada para startups", publico_alvo=["ICT"]) == ["ICT"]
    # a Embrapii credencia sempre ICTs, mesmo que o texto cite empresas
    assert publico("embrapii", "Chamada nº 2", "Projetos com empresas") == ["ICT"]
    # no CNPq o texto decide; sem nada no texto, pesquisador
    assert publico("cnpq", "Chamada nº 2", "Convida ICTs") == ["ICT"]
    assert publico("cnpq", "Chamada nº 2") == ["pesquisador"]


def test_ciencias_sociais_sao_area_do_saber_nao_tema_social():
    # caso real: fapesp-18456
    temas = classificar_temas(
        "Chamada de Programa BIOTA-FAPESP – Biota Síntese e Transformação",
        "Área: interdisciplinaridade entre Ciências Naturais e Sociais. Modalidade: Auxílio à Pesquisa - Regular.",
    )
    assert "social" not in temas
    assert "socioambiental" in temas
    assert "social" not in classificar_temas("Edital X", "Áreas: Ciências Humanas e Sociais")
    assert "social" not in classificar_temas("Edital X", "Bolsas em Ciências Sociais Aplicadas")
    assert "social" in classificar_temas("Edital de inovação social")
