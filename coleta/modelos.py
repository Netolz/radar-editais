"""Formatos de dados do radar: Edital e Fonte.

Todo coletor devolve uma lista de Edital validada por estes modelos; só o
__main__ grava o JSON.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Status = Literal[
    "aberto",
    "encerrando",
    "encerrado",
    "fluxo contínuo",
    "previsto",
    "sem prazo informado",
    "retirado da fonte",
]
PrazoPrecisao = Literal["dia", "mes", "indefinido"]


class Etapa(BaseModel):
    """Um prazo de uma chamada (pré-proposta, proposta completa, inscrições)."""

    model_config = ConfigDict(extra="forbid")

    nome: str = Field(min_length=1)
    data: date


class Documento(BaseModel):
    """Link para um arquivo oficial (edital, anexo, retificação)."""

    model_config = ConfigDict(extra="forbid")

    titulo: str = Field(min_length=1)
    url: str = Field(pattern=r"^https?://")


class Edital(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    fonte_id: str = Field(min_length=1)
    titulo: str = Field(min_length=3)
    url: str = Field(pattern=r"^https?://")
    orgao: str = Field(min_length=1)
    resumo: str | None = None

    data_abertura: date | None = None
    etapas: list[Etapa] = Field(default_factory=list)
    data_encerramento: date | None = None
    prazo_texto: str | None = None
    prazo_precisao: PrazoPrecisao
    fluxo_continuo: bool
    status: Status

    valor_total: float | None = None
    valor_por_projeto: float | None = None
    tipo_apoio: list[str] = Field(default_factory=list)
    publico_alvo: list[str] = Field(default_factory=list)
    temas: list[str] = Field(default_factory=list)
    abrangencia: list[str] = Field(default_factory=list)
    documentos: list[Documento] = Field(default_factory=list)

    coletado_em: datetime
    atualizado_em: datetime
    visto_pela_ultima_vez: datetime
    hash_conteudo: str = Field(min_length=16)
    extraido_por: Literal["regra", "ia"]

    # Quantas coletas bem-sucedidas seguidas da fonte não trouxeram este edital.
    # Com 4, o status vira "retirado da fonte" (se o prazo ainda não venceu).
    coletas_ausente: int = Field(default=0, ge=0)

    @field_validator("coletado_em", "atualizado_em", "visto_pela_ultima_vez")
    @classmethod
    def _com_fuso(cls, valor: datetime) -> datetime:
        if valor.tzinfo is None:
            raise ValueError("data e hora precisam de fuso horário")
        return valor

    @field_validator("etapas")
    @classmethod
    def _etapas_em_ordem(cls, etapas: list[Etapa]) -> list[Etapa]:
        return sorted(etapas, key=lambda e: e.data)


class Fonte(BaseModel):
    """Uma entrada do fontes.yaml."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9_]+$")
    nome: str
    grupo: str
    prioridade: Literal["A", "B", "C"]
    tipo: Literal["api", "sob_medida", "govbr", "rss", "html_lista", "ia"]
    urls: list[str] = Field(min_length=1)
    url_institucional: str
    marcador: str = Field(min_length=3)
    abrangencia_padrao: str
    temas_padrao: list[str] = Field(default_factory=list)
    fase: int

    @property
    def marcador_definido(self) -> bool:
        return self.marcador != "A_DEFINIR"
