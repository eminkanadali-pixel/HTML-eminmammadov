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
