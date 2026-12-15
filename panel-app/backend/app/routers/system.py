"""Sistem məlumatı və yedəkləmə endpoint-ləri."""

from fastapi import APIRouter

from ..schemas import BackupResponse, BackupsResponse, SystemInfoResponse
from ..services import system as system_service

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/system/info", response_model=SystemInfoResponse)
def system_info():
    return system_service.system_info()


@router.get("/backups", response_model=BackupsResponse)
def backups():
    return {"ok": True, "items": system_service.backup_files()}


@router.post("/backup", response_model=BackupResponse)
def create_backup():
    return {"ok": True, "backup": system_service.create_system_backup()}
