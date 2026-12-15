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
    field: Literal["star", "read", "status", "archived"]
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
    match_score: int = 0
    match_reasons: list[str] = Field(default_factory=list)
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
    total: int = 0
    limit: int = 0
    offset: int = 0
    has_more: bool = False
    page: int = 1
    page_size: int = 0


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


# ---------------------------------------------------------------------------
# Profil, qeydlər, kataloq, kalendar və export
# ---------------------------------------------------------------------------
class ProfilePayload(BaseModel):
    model_config = ConfigDict(extra="ignore")

    full_name: str = Field(default="", max_length=120)
    headline: str = Field(default="", max_length=160)
    skills: list[str] = Field(default_factory=list)
    experience_years: int = Field(default=0, ge=0, le=60)
    languages: list[str] = Field(default_factory=list)
    remote_pref: Literal["", "remote", "hybrid", "ofis"] = ""
    location: str = Field(default="", max_length=80)
    min_salary: int = Field(default=0, ge=0, le=1_000_000)


class ProfileOut(ProfilePayload):
    updated_at: str = ""


class ProfileResponse(BaseModel):
    ok: bool = True
    profile: ProfileOut


class RecommendationsResponse(BaseModel):
    ok: bool = True
    has_profile: bool = False
    items: list[ItemOut] = Field(default_factory=list)
    profile: ProfileOut


class NoteCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    uid: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=2000)
    kind: Literal["note", "interview", "task", "contact"] = "note"


class NoteUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    body: str | None = Field(default=None, min_length=1, max_length=2000)
    kind: Literal["note", "interview", "task", "contact"] | None = None


class NoteOut(BaseModel):
    id: int
    uid: str
    body: str
    kind: str = "note"
    created_at: str = ""
    updated_at: str = ""


class NotesResponse(BaseModel):
    ok: bool = True
    items: list[NoteOut]


class NoteResponse(BaseModel):
    ok: bool = True
    item: NoteOut


class NotificationSettingsPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")

    keywords: list[str] = Field(default_factory=list, max_length=30)
    blacklist_keywords: list[str] | None = Field(default=None, max_length=60)
    boost_keywords: list[str] | None = Field(default=None, max_length=60)
    interest_keywords: list[str] | None = Field(default=None, max_length=60)
    city: str | None = Field(default=None, max_length=60)
    source_types: list[str] | None = Field(default=None, max_length=4)


class NotificationSettingsResponse(BaseModel):
    ok: bool = True
    keywords: list[str]
    blacklist_keywords: list[str] = Field(default_factory=list)
    boost_keywords: list[str] = Field(default_factory=list)
    interest_keywords: list[str] = Field(default_factory=list)
    city: str = ""
    source_types: list[str] = Field(default_factory=list)
    path: str = ""


class CompanyOut(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str
    name: str
    website: str = ""
    careers_url: str = ""
    sector: str = ""
    city: str = ""
    source: str = ""
    open_jobs: int = 0
    new_jobs: int = 0
    latest: str = ""


class CompaniesResponse(BaseModel):
    ok: bool = True
    total: int = 0
    open_jobs: int = 0
    items: list[CompanyOut]


# ---------------------------------------------------------------------------
# Xatırlatmalar, ağıllı axtarış, CRM xülasəsi, sistem
# ---------------------------------------------------------------------------
class ReminderCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: str = Field(min_length=1, max_length=200)
    due_at: str = Field(min_length=8, max_length=32)
    uid: str = Field(default="", max_length=200)


class ReminderUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: str | None = Field(default=None, min_length=1, max_length=200)
    due_at: str | None = Field(default=None, min_length=8, max_length=32)
    done: bool | None = None


class ReminderSnooze(BaseModel):
    model_config = ConfigDict(extra="ignore")

    minutes: int = Field(default=60, ge=5, le=43200)


class ReminderOut(BaseModel):
    id: int
    uid: str = ""
    title: str
    due_at: str
    done: bool = False
    created_at: str = ""
    updated_at: str = ""


class RemindersResponse(BaseModel):
    ok: bool = True
    items: list[ReminderOut]


class ReminderResponse(BaseModel):
    ok: bool = True
    item: ReminderOut


class SearchResponse(BaseModel):
    ok: bool = True
    query: str = ""
    kind: str = "all"
    total: int = 0
    items: list[ItemOut]


class ApplicationsSummaryResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    ok: bool = True
    starred: int = 0
    applied: int = 0
    by_status: dict[str, int] = Field(default_factory=dict)
    response_rate: int = 0
    entries: list[dict[str, Any]] = Field(default_factory=list)
    notes: dict[str, Any] = Field(default_factory=dict)
    reminders: dict[str, Any] = Field(default_factory=dict)


class SystemInfoResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    app: str = ""
    version: str = ""
    python: str = ""
    platform: str = ""
    root: str = ""
    state_db: str = ""
    items_db: str = ""
    items_db_exists: bool = False
    migration_version: int = 0
    backup_dir: str = ""
    backups: list[dict[str, Any]] = Field(default_factory=list)


class BackupResponse(BaseModel):
    ok: bool = True
    backup: dict[str, Any] = Field(default_factory=dict)


class BackupsResponse(BaseModel):
    ok: bool = True
    items: list[dict[str, Any]] = Field(default_factory=list)


class RateOut(BaseModel):
    code: str
    name: str = ""
    nominal: int = 1
    value: float
    date: str = ""
    updated_at: str = ""


class RatesResponse(BaseModel):
    ok: bool = True
    available: bool = False
    base: str = "AZN"
    source: str = ""
    source_url: str = ""
    date: str = ""
    updated_at: str = ""
    stale: bool = False
    error: str = ""
    items: list[RateOut] = Field(default_factory=list)


class SourceHealthOut(BaseModel):
    model_config = ConfigDict(extra="allow")

    source: str
    source_type: str = "news"
    category: str = ""
    source_url: str = ""
    active: bool = False
    status: str = "unknown"
    enabled: bool = True
    last_run_at: str = ""
    last_success: str = ""
    last_error: str = ""
    last_error_at: str = ""
    error_count: int = 0
    new_items: int = 0
    items_found: int = 0
    http_status: int | None = None
    duration_ms: int = 0
    interval_minutes: int = 120
    next_update: str = ""


class SourceHealthResponse(BaseModel):
    ok: bool = True
    generated_at: str = ""
    total: int = 0
    healthy: int = 0
    failing: int = 0
    vacancy_total: int = 0
    news_total: int = 0
    vacancy: list[SourceHealthOut] = Field(default_factory=list)
    news: list[SourceHealthOut] = Field(default_factory=list)
    items: list[SourceHealthOut] = Field(default_factory=list)
