"""Pydantic sxemləri — sorğu validasiyası və API müqaviləsi."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    password: str = Field(default="", max_length=200)


class StateUpdate(BaseModel):
    """Ulduz / oxunmuş / status dəyişikliyi."""

    model_config = ConfigDict(extra="ignore")

    uid: str = Field(min_length=1, max_length=200)
    field: Literal["star", "read", "status"]
    value: str = Field(default="1", max_length=100)
    item: dict[str, Any] | None = None


class AiAnalyzeRequest(BaseModel):
    """Elan/vakansiyanın AI təhlili və ya müraciət mətni."""

    model_config = ConfigDict(extra="ignore")

    mode: Literal["summary", "apply"] = "summary"
    kind: str = Field(default="", max_length=40)
    title: str = Field(min_length=1, max_length=300)
    company: str = Field(default="", max_length=200)
    source: str = Field(default="", max_length=120)
    location: str = Field(default="", max_length=120)
    salary: str = Field(default="", max_length=120)
    tags: str = Field(default="", max_length=300)
    description: str = Field(default="", max_length=1400)


class AiDigestRequest(BaseModel):
    """Son elanların qısa AI xülasəsi."""

    model_config = ConfigDict(extra="ignore")

    hours: int = Field(default=24, ge=1, le=24 * 30)
    kind: str = Field(default="all", max_length=40)


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    database: str
    generated_at: str
    opportunities: int
    items: dict[str, Any]


class ErrorInfo(BaseModel):
    code: str
    message: str
    request_id: str


class ErrorResponse(BaseModel):
    detail: str | None = None
    error: ErrorInfo
