"""Profil və fərdi tövsiyələr endpoint-ləri."""

from fastapi import APIRouter

from ..schemas import (
    ProfilePayload,
    ProfileResponse,
    RecommendationsResponse,
)
from ..services import job_rules as job_rules_service
from ..services import profile as profile_service

router = APIRouter(prefix="/api", tags=["profile"])


@router.get("/profile", response_model=ProfileResponse)
def get_profile():
    return {"ok": True, "profile": profile_service.get_profile()}


@router.put("/profile", response_model=ProfileResponse)
def put_profile(payload: ProfilePayload):
    saved = profile_service.save_profile(payload.model_dump())
    return {"ok": True, "profile": saved}


@router.delete("/profile")
def delete_profile():
    profile_service.clear_profile()
    return {"ok": True}


@router.get("/recommendations", response_model=RecommendationsResponse)
def recommendations(limit: int = 12):
    data = profile_service.recommendations(limit=limit)
    return {"ok": True, **data}


@router.get("/recommendations/rules")
def recommendation_rules(limit: int = 8):
    return {"ok": True, **job_rules_service.recommend_rules(limit=limit)}
