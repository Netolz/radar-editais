"""Coletor do Transferegov: programas federais que recebem propostas voluntárias.

Usa os dados abertos do portal oficial da API (api-publica.transferegov...):

- siconv_programa.zip: CSV diário com todos os programas desde 2008, uma linha
  por programa, UF e natureza jurídica. Só interessam os "DISPONIBILIZADO" com a
  janela de proposta voluntária (DT_PROG_*_RECEB_PROP) ainda não vencida.
  "CADASTRADO" é rascunho do órgão e "INATIVO" foi cancelado: ficam de fora. As
  janelas de emenda parlamentar e de beneficiário específico não são abertas ao
  público e também ficam de fora.
- data_carga_siconv.zip: dia em que o CSV foi gerado. Mais de 2 dias = falha.
- /discricionarias/todos-programas: descrição de cada programa aberto.
- /parcerias/programa: programas do módulo novo (Parcerias), poucos por ano.
"""

from __future__ import annotations

import csv
import io
import json
import re
import zipfile
from dataclasses import dataclass, field
from datetime import date, datetime
from urllib.parse import urljoin

from coleta.classificar import classificar_temas, classificar_tipo_apoio, resumir_ufs
from coleta.coletores.base import ErroColeta, conferir_marcador, cortar_resumo
from coleta.modelos import Documento, Edital, Etapa, Fonte
from coleta.normalizar import (
    Prazo,
    criar_edital,
    encontrar_datas,
    id_estavel,
    limpar_espacos,
    parse_data_br,
    sem_acento,
)
from coleta.rede import ErroRede, Rede

DIAS_TOLERADOS = 2
MAX_PAGINAS = 10
CSV_PROGRAMAS = "/downloads/dadosgov/siconv_programa.zip"
CSV_DATA_CARGA = "/downloads/dadosgov/data_carga_siconv.zip"
API_PROGRAMA = "/discricionarias/todos-programas?id_programa={id}&tamanho_da_pagina=1"
API_PARCERIAS = "/parcerias/programa?ano_programa={ano}&tamanho_da_pagina=100&pagina={pagina}"
API_PARCERIA = "/parcerias/programa?id_programa={id}"

# Consulta pública "Acesso Livre", com o usuário de visitante que o próprio
# gov.br publica em gov.br/transferegov/pt-br/sistemas/acesso-livre.
PAGINA_PROGRAMA = (
    "https://discricionarias.transferegov.sistema.gov.br/voluntarias/ForwardAction.do"
    "?modulo=programa&path=/ConsultarPrograma/ResultadoDaConsultaDeProgramaDeConvenioDetalhar.do"
    "&id={id}&Usr=guest&Pwd=guest"
)
PAGINA_ACESSO_LIVRE = "https://www.gov.br/transferegov/pt-br/sistemas/acesso-livre"

COLUNAS = (
    "DESC_ORGAO_SUP_PROGRAMA",
    "ID_PROGRAMA",
    "COD_PROGRAMA",
    "NOME_PROGRAMA",
    "SIT_PROGRAMA",
    "DT_PROG_INI_RECEB_PROP",
    "DT_PROG_FIM_RECEB_PROP",
    "MODALIDADE_PROGRAMA",
    "NATUREZA_JURIDICA_PROGRAMA",
    "UF_PROGRAMA",
)
PUBLICO_POR_NATUREZA = {
    "Organização da Sociedade Civil": "OSC",
    "Administração Pública Municipal": "município",
    "Administração Pública Estadual ou do Distrito Federal": "estado",
    "Consórcio Público": "consórcio público",
    "Empresa pública/Sociedade de economia mista": "empresa pública",
}
TEMAS_POR_ORGAO = {
    "agricultura": ["agro"],
    "desenvolvimento agrario": ["agro", "social"],
    "pesca": ["agro"],
    "educacao": ["educacao"],
    "saude": ["saude"],
    "cultura": ["cultura"],
    "meio ambiente": ["socioambiental"],
    "ciencia": ["cti"],
    "justica e seguranca": ["seguranca"],
    "assistencia social": ["social"],
    "direitos humanos": ["social"],
    "mulheres": ["social"],
    "igualdade racial": ["social"],
    "cidades": ["infraestrutura"],
    "transportes": ["infraestrutura"],
    "minas e energia": ["energia"],
}
_ACENTOS = {
    "ministerio": "Ministério",
    "educacao": "Educação",
    "saude": "Saúde",
    "justica": "Justiça",
    "seguranca": "Segurança",
    "publica": "Pública",
    "ciencia": "Ciência",
    "inovacao": "Inovação",
}
_MINUSCULAS = {"a", "as", "da", "das", "de", "do", "dos", "e", "em", "o", "os"}


@dataclass
class Programa:
    id: str
    codigo: str
    nome: str
    orgao: str
    inicio: date | None
    fim: date
    ufs: set[str] = field(default_factory=set)
    naturezas: set[str] = field(default_factory=set)
    modalidades: set[str] = field(default_factory=set)


def nome_do_orgao(texto: str) -> str:
    """"MINISTERIO DA EDUCACAO" -> "Ministério da Educação"."""
    palavras = []
    for i, palavra in enumerate(limpar_espacos(texto).lower().split()):
        nucleo = palavra.strip(",.")
        novo = _ACENTOS.get(nucleo) or (nucleo if i and nucleo in _MINUSCULAS else nucleo.capitalize())
        palavras.append(palavra.replace(nucleo, novo) if nucleo else palavra)
    return " ".join(palavras)


def temas_do_orgao(orgao: str) -> list[str]:
    normal = sem_acento(orgao).lower()
    return [t for chave, temas in TEMAS_POR_ORGAO.items() if re.search(rf"\b{chave}\b", normal) for t in temas]


def _abrir_zip(conteudo: bytes, nome: str) -> zipfile.ZipFile:
    try:
        arquivo = zipfile.ZipFile(io.BytesIO(conteudo))
        if not arquivo.namelist():
            raise zipfile.BadZipFile("vazio")
        return arquivo
    except zipfile.BadZipFile as erro:
        raise ErroColeta(f"{nome} do Transferegov não é um ZIP válido: {erro}") from erro


def conferir_data_da_carga(conteudo: bytes, hoje: date) -> date:
    """O CSV é refeito todo dia; mais de 2 dias parado é falha, não dado bom."""
    with _abrir_zip(conteudo, "data_carga_siconv.zip") as z:
        texto = z.read(z.namelist()[0]).decode("utf-8-sig", errors="replace")
    datas = encontrar_datas(texto)
    if not datas:
        raise ErroColeta("data da carga do Transferegov não encontrada")
    carga = max(datas)
    if (hoje - carga).days > DIAS_TOLERADOS:
        raise ErroColeta(f"dados abertos do Transferegov parados desde {carga:%d/%m/%Y}")
    return carga


def ler_programas(conteudo: bytes, hoje: date) -> dict[str, Programa]:
    """Programas disponibilizados com a janela voluntária aberta ou por abrir."""
    programas: dict[str, Programa] = {}
    linhas = 0
    with _abrir_zip(conteudo, "siconv_programa.zip") as z, z.open(z.namelist()[0]) as bruto:
        leitor = csv.reader(io.TextIOWrapper(bruto, encoding="utf-8-sig", newline=""), delimiter=";")
        cabecalho = next(leitor, [])
        faltam = [c for c in COLUNAS if c not in cabecalho]
        if faltam:
            raise ErroColeta(f"colunas sumiram do CSV do Transferegov: {', '.join(faltam)}")
        pos = {c: cabecalho.index(c) for c in COLUNAS}
        ultima = max(pos.values())
        for linha in leitor:
            linhas += 1
            if len(linha) <= ultima or linha[pos["SIT_PROGRAMA"]] != "DISPONIBILIZADO":
                continue
            fim = parse_data_br(linha[pos["DT_PROG_FIM_RECEB_PROP"]])
            if fim is None or fim < hoje:
                continue
            id_programa = linha[pos["ID_PROGRAMA"]].strip()
            nome = limpar_espacos(linha[pos["NOME_PROGRAMA"]])
            if not id_programa.isdigit() or len(nome) < 3:
                continue
            programa = programas.setdefault(
                id_programa,
                Programa(
                    id=id_programa,
                    codigo=linha[pos["COD_PROGRAMA"]].strip(),
                    nome=nome,
                    orgao=nome_do_orgao(linha[pos["DESC_ORGAO_SUP_PROGRAMA"]]),
                    inicio=parse_data_br(linha[pos["DT_PROG_INI_RECEB_PROP"]]),
                    fim=fim,
                ),
            )
            programa.ufs.add(linha[pos["UF_PROGRAMA"]].strip())
            programa.naturezas.add(linha[pos["NATUREZA_JURIDICA_PROGRAMA"]].strip())
            programa.modalidades.add(limpar_espacos(linha[pos["MODALIDADE_PROGRAMA"]]).lower())
    if linhas == 0:
        raise ErroColeta("CSV de programas do Transferegov veio vazio")
    return programas


def _registros(texto: str, url: str) -> dict:
    try:
        dados = json.loads(texto)
    except ValueError as erro:
        raise ErroColeta(f"resposta que não é JSON em {url}") from erro
    if not isinstance(dados, dict) or not isinstance(dados.get("data"), list):
        raise ErroColeta(f'resposta sem a lista "data" em {url}')
    return dados


def _prazo(inicio: date | None, fim: date) -> Prazo:
    janela = f"{inicio:%d/%m/%Y} a {fim:%d/%m/%Y}" if inicio else f"até {fim:%d/%m/%Y}"
    return Prazo(texto=f"Recebimento de propostas: {janela}", precisao="dia", datas=(fim,))


def _temas(fonte: Fonte, orgao: str, titulo: str, texto: str | None) -> list[str]:
    fixos = [*fonte.temas_padrao, *temas_do_orgao(orgao), *classificar_temas(titulo)]
    # As descrições daqui são longas e citam "tecnologia" e "inovação" de passagem:
    # cti só entra pelo órgão ou pelo título.
    todos = [*fixos, *(t for t in classificar_temas(titulo, texto) if t != "cti")]
    return list(dict.fromkeys(todos))


def montar(programa: Programa, detalhe: dict | None, fonte: Fonte, agora: datetime) -> Edital:
    """`detalhe` é None quando a consulta da descrição falhou."""
    incompleto, detalhe = detalhe is None, detalhe or {}
    descricao = limpar_espacos(detalhe.get("descricao"))
    publico = [PUBLICO_POR_NATUREZA[n] for n in PUBLICO_POR_NATUREZA if n in programa.naturezas]
    modalidades = " ou ".join(sorted(programa.modalidades))
    return criar_edital(
        fonte=fonte,
        agora=agora,
        id=id_estavel(fonte.id, codigo=programa.id),
        titulo=programa.nome,
        url=PAGINA_PROGRAMA.format(id=programa.id),
        orgao=programa.orgao or None,
        resumo=cortar_resumo(descricao) or f"Programa {programa.codigo}, por {modalidades}.",
        data_abertura=programa.inicio,
        etapas=[Etapa(nome="Recebimento de propostas", data=programa.fim)],
        prazo=_prazo(programa.inicio, programa.fim),
        temas=_temas(fonte, programa.orgao, programa.nome, descricao),
        publico_alvo=publico,
        # Convênio, contrato de repasse e termo de fomento são repasse sem devolução,
        # mas o termo de compromisso também serve a financiamento (ex.: FIIS).
        tipo_apoio=["crédito" if "crédito" in classificar_tipo_apoio("", descricao) else "não reembolsável"],
        abrangencia=resumir_ufs(programa.ufs),
        incompleto=incompleto,
    )


def _data_iso(texto: str | None) -> date | None:
    m = re.match(r"\d{4}-\d{2}-\d{2}", texto or "")
    try:
        return date.fromisoformat(m.group(0)) if m else None
    except ValueError:
        return None


def montar_parceria(item: dict, fonte: Fonte, agora: datetime, base: str) -> Edital | None:
    """Programa do módulo Parcerias aberto a qualquer interessado ("espontâneo")."""
    fim = _data_iso(item.get("dt_fim_beneficiario_espontaneo"))
    nome = limpar_espacos(item.get("nm_programa"))
    if item.get("situacao_programa") != "Disponibilizado" or fim is None or len(nome) < 3:
        return None
    if fim < agora.date():
        return None
    inicio = _data_iso(item.get("dt_inicio_beneficiario_espontaneo"))
    orgao = limpar_espacos(item.get("nm_ente_superior"))
    objetivo = limpar_espacos(item.get("ds_objetivo"))
    texto = f"{objetivo} {limpar_espacos(item.get('ds_publico_alvo'))}"
    incentivo = "incentivo" in (item.get("tp_instrumento") or "").lower()
    return criar_edital(
        fonte=fonte,
        agora=agora,
        id=id_estavel(fonte.id, codigo=f"parcerias-{item['id_programa']}"),
        titulo=nome,
        # o módulo Parcerias não tem página pública por programa: vai o registro oficial
        url=urljoin(base, API_PARCERIA.format(id=item["id_programa"])),
        orgao=orgao or None,
        resumo=cortar_resumo(objetivo),
        data_abertura=inicio,
        etapas=[Etapa(nome="Recebimento de propostas", data=fim)],
        prazo=_prazo(inicio, fim),
        documentos=[Documento(titulo="Transferegov: acesso livre", url=PAGINA_ACESSO_LIVRE)],
        temas=_temas(fonte, orgao, nome, texto),
        tipo_apoio=["incentivo fiscal"] if incentivo else ["não reembolsável"],
        texto_classificacao=texto,
    )


def _coletar_parcerias(fonte: Fonte, rede: Rede, agora: datetime, base: str) -> list[Edital]:
    editais = []
    for ano in (agora.year - 1, agora.year):
        for pagina in range(1, MAX_PAGINAS + 1):
            url = urljoin(base, API_PARCERIAS.format(ano=ano, pagina=pagina))
            dados = _registros(rede.baixar(url).texto, url)
            editais.extend(
                e for item in dados["data"] if (e := montar_parceria(item, fonte, agora, base))
            )
            if pagina >= int(dados.get("total_pages") or 1):
                break
        else:
            raise ErroColeta(f"mais de {MAX_PAGINAS} páginas de programas em Parcerias/{ano}")
    return editais


def coletar(fonte: Fonte, rede: Rede, agora: datetime) -> list[Edital]:
    base = fonte.urls[0]
    resposta = rede.baixar(base)
    conferir_marcador(resposta.texto, fonte.marcador_de(base), base)

    hoje = agora.date()
    conferir_data_da_carga(rede.baixar_bytes(urljoin(base, CSV_DATA_CARGA)), hoje)
    programas = ler_programas(rede.baixar_bytes(urljoin(base, CSV_PROGRAMAS)), hoje)

    editais = []
    for programa in programas.values():
        url = urljoin(base, API_PROGRAMA.format(id=programa.id))
        try:
            detalhe = next(iter(_registros(rede.baixar(url).texto, url)["data"]), {})
        except (ErroRede, ErroColeta):
            detalhe = None  # sem a descrição, o programa segue com os dados do CSV
        editais.append(montar(programa, detalhe, fonte, agora))
    return editais + _coletar_parcerias(fonte, rede, agora, base)
