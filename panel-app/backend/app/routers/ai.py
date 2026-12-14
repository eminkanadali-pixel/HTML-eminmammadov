"""Lokal AI (Ollama) endpoint-ləri."""

from fastapi import APIRouter

from .. import ai_service
from ..schemas import AiAnalyzeRequest, AiDigestRequest

router = APIRouter(prefix="/api/ai", tags=["ai"])


@router.get("/status")
def ai_status():
    return ai_service.status()


@router.post("/analyze")
def ai_analyze(payload: AiAnalyzeRequest):
    return ai_service.analyze(payload.model_dump())


@router.post("/digest")
def ai_digest(payload: AiDigestRequest):
    return ai_service.digest(hours=payload.hours, kind=payload.kind)
