"""Frozen wire contract between the Core service and the Agent service (v1)."""

import re
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Role = Literal["money", "email", "phone", "id", "text", "date", "number"]
DType = Literal["object", "int64", "float64", "bool", "datetime64[ns]", "category"]
Status = Literal["ok", "clarify"]

_NAME_RE = re.compile(r"^[\w \-]{1,64}$")
_MAX_QUESTION_LENGTH = 2000


class Column(BaseModel):
    """Masked column metadata: alias name, dtype, and optional role."""

    model_config = ConfigDict(extra="forbid")

    name: str
    dtype: DType
    role: Role | None = None

    @field_validator("name")
    @classmethod
    def _validate_name(cls, value: str) -> str:
        if not _NAME_RE.fullmatch(value):
            raise ValueError(r"name must match ^[\w \-]{1,64}$")
        return value


class AgentRequest(BaseModel):
    """Masked metadata plus the rewritten question. Never carries CSV rows."""

    model_config = ConfigDict(extra="forbid")

    row_count: Annotated[int, Field(ge=0)]
    columns: Annotated[list[Column], Field(min_length=1)]
    question: Annotated[str, Field(min_length=1, max_length=_MAX_QUESTION_LENGTH)]

    @field_validator("columns")
    @classmethod
    def _validate_unique_columns(cls, value: list[Column]) -> list[Column]:
        names = [column.name for column in value]
        if len(names) != len(set(names)):
            raise ValueError("column names must be unique")
        return value

    @field_validator("question")
    @classmethod
    def _validate_question(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("question must not be blank")
        return value


class AgentReply(BaseModel):
    """Structured reply: generated code or one clarification question."""

    model_config = ConfigDict(extra="forbid")

    status: Status
    code: str | None = None
    columns_used: list[Annotated[str, Field(min_length=1)]] = Field(default_factory=list)
    clarification: str | None = None

    @field_validator("columns_used")
    @classmethod
    def _validate_unique_columns_used(cls, value: list[str]) -> list[str]:
        if len(value) != len(set(value)):
            raise ValueError("columns_used must be unique")
        return value

    @model_validator(mode="after")
    def _validate_status_consistency(self) -> Self:
        if self.status == "ok":
            if not self.code:
                raise ValueError("status 'ok' requires non-empty code")
            if self.clarification is not None:
                raise ValueError("status 'ok' must not carry clarification")
        else:
            if not self.clarification:
                raise ValueError("status 'clarify' requires clarification")
            if self.code is not None:
                raise ValueError("status 'clarify' must not carry code")
            if self.columns_used:
                raise ValueError("status 'clarify' must not carry columns_used")
        return self
