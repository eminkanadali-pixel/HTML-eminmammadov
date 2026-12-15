"""Elan qeydləri (CRM) endpoint-ləri."""

from fastapi import APIRouter, Query

from ..errors import ApiError
from ..schemas import NoteCreate, NoteResponse, NotesResponse, NoteUpdate
from ..services import notes as notes_service

router = APIRouter(prefix="/api", tags=["notes"])


@router.get("/notes", response_model=NotesResponse)
def list_notes(
    uid: str = Query(default="", max_length=200),
    limit: int = Query(default=200, ge=1, le=500),
):
    return {"ok": True, "items": notes_service.list_notes(uid=uid or None, limit=limit)}


@router.post("/notes", response_model=NoteResponse)
def create_note(payload: NoteCreate):
    try:
        note = notes_service.create_note(payload.uid, payload.body, payload.kind)
    except ValueError as exc:
        raise ApiError("invalid_note", "Qeyd məlumatı düzgün deyil", 422) from exc
    return {"ok": True, "item": note}


@router.patch("/notes/{note_id}", response_model=NoteResponse)
def update_note(note_id: int, payload: NoteUpdate):
    try:
        note = notes_service.update_note(note_id, payload.body, payload.kind)
    except ValueError as exc:
        raise ApiError("invalid_note", "Qeyd məlumatı düzgün deyil", 422) from exc
    if note is None:
        raise ApiError("not_found", "Qeyd tapılmadı", 404)
    return {"ok": True, "item": note}


@router.delete("/notes/{note_id}")
def delete_note(note_id: int):
    if not notes_service.delete_note(note_id):
        raise ApiError("not_found", "Qeyd tapılmadı", 404)
    return {"ok": True}
