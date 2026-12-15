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


# ---------------------------------------------------------------------------
# Tam API cavab sxemləri (service-layer refactoru)
# ---------------------------------------------------------------------------
class ItemOut(BaseModel):
    model_config = ConfigDict(extra="allow")

    uid: str
    kind: str
    title: str
    url: str = ""
    source: str = ""
    company: str = ""
    location: str = ""
    salary: str = ""
    tags: str = ""
    published: str = ""
    published_ts: int = 0
    first_seen: str = ""
    last_seen: str = ""
    score: int = 0
    image: str = ""
    source_url: str = ""
    description: str = ""
    contact: str = ""
    company_url: str = ""
    deadline: str = ""
    employment_type: str = ""
    is_new: int = 0
    star: str = "0"
    is_read: str = "0"
    status: str = ""


class CountEntry(BaseModel):
    total: int = 0
    new: int = 0


class ItemsResponse(BaseModel):
    ok: bool = True
    items: list[ItemOut]
    counts: dict[str, CountEntry]


class ItemDetailResponse(BaseModel):
    ok: bool = True
    item: ItemOut


class CountsResponse(BaseModel):
    ok: bool = True
    counts: dict[str, CountEntry]
    generated_at: str = ""


class RunOut(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: int
    started: str = ""
    finished: str = ""
    added: int = 0
    total: int = 0
    errors: str = ""


class StatsResponse(BaseModel):
    ok: bool = True
    stats: list[dict[str, Any]]
    counts: dict[str, CountEntry]
    runs: list[RunOut]


class StateResponse(BaseModel):
    ok: bool = True
    state: dict[str, dict[str, str]]
    items: list[dict[str, Any]]


class BulkStateRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    updates: list[StateUpdate] = Field(min_length=1, max_length=500)


class StatusHistoryItemOut(BaseModel):
    id: int
    uid: str
    value: str = ""
    ts: str = ""
    title: str = ""
    company: str = ""
    url: str = ""


class StatusHistoryResponse(BaseModel):
    ok: bool = True
    items: list[StatusHistoryItemOut]


class AuthStatusResponse(BaseModel):
    ok: bool = True
    required: bool
    authenticated: bool


class OpportunityOut(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: Any = ""
    kind: Any = ""
    title: Any = ""
    organization: Any = ""
    country: Any = ""
    deadline: Any = ""
    official_url: Any = ""
    source_url: Any = ""
    deadline_url: Any = ""
    deadline_note: Any = ""
    deadline_checked: Any = ""
    status: Any = "active"
    verified: bool = False
    featured: bool = False
    levels: list[str] = Field(default_factory=list)


class OpportunitiesResponse(BaseModel):
    ok: bool = True
    items: list[OpportunityOut]
    total: int
    meta: dict[str, Any]


class OpportunityHealthResponse(BaseModel):
    ok: bool = True
    total: int = 0
    active: int = 0
    archived: int = 0
    expired: int = 0
    expiring_soon: int = 0
    verified: int = 0
    stale: int = 0
    last_checked: str = ""


class DeadlineReportResponse(BaseModel):
    ok: bool = True
    total: int
    max_age_days: int
    stale: list[dict[str, Any]]
    expired: list[dict[str, Any]]
    missing_iso: list[dict[str, Any]]


class MetaResponse(BaseModel):
    ok: bool = True
    countries: list[str]
    levels: list[str]
    funding: list[str]
    languages: list[str]
    employment: list[str]
    visa: list[str]
    categories: list[str]
    kinds: list[str]


class SourceStatOut(BaseModel):
    source: str = ""
    kind: str = ""
    total: int = 0
    new: int = 0
    latest: str = ""


class SourceStatsResponse(BaseModel):
    ok: bool = True
    total: int
    items: list[SourceStatOut]


class AnalyticsSummaryResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    ok: bool = True
    generated_at: str = ""
    database: str = "error"
    counts: dict[str, CountEntry]
    stats: list[dict[str, Any]]
    runs: list[RunOut]
    sources: list[SourceStatOut]
    freshness: dict[str, Any]
    state: dict[str, Any]
    opportunities: OpportunityHealthResponse


class SavedSearchCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str = Field(min_length=1, max_length=80)
    params: dict[str, Any] = Field(default_factory=dict)


class SavedSearchOut(BaseModel):
    id: int
    name: str
    params: dict[str, Any]
    created_at: str = ""
    updated_at: str = ""


class SavedSearchListResponse(BaseModel):
    ok: bool = True
    items: list[SavedSearchOut]


class SavedSearchResponse(BaseModel):
    ok: bool = True
    item: SavedSearchOut
