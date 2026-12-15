"""Admin əməliyyatları: məlumat yenilənməsi (fetch_all + dashboard + site)."""

import asyncio
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import TypedDict

from fastapi import APIRouter, HTTPException, Request

from ..config import settings
from ..paths import DATA_ROOT, ROOT

router = APIRouter(prefix="/api", tags=["admin"])

TOOLS = Path(os.environ.get("PANEL_TOOLS_DIR", "") or (ROOT / "tools"))


def python_executable() -> str:
    """Yeniləmə skriptlərini işlədən Python interpretatoru.

    Frozen `.exe`-də `sys.executable` proqramın özüdür; ona görə layihə venv-i
    və ya `PANEL_PYTHON` istifadə olunur.
    """
    if getattr(sys, "frozen", False):
        override = os.environ.get("PANEL_PYTHON", "").strip()
        if override and Path(override).exists():
            return override
        venv_py = ROOT / "panel-app" / "backend" / ".venv" / "Scripts" / "python.exe"
        if venv_py.exists():
            return str(venv_py)
    return sys.executable


class UpdateState(TypedDict):
    running: bool
    last_started: float
    last_finished: str


UPDATE_LOCK = threading.Lock()
UPDATE_STATE: UpdateState = {"running": False, "last_started": 0.0, "last_finished": ""}


def _hidden_process_kwargs(env: dict[str, str], capture: bool = True) -> dict:
    """Windows-da arxa plan skriptlərinin qara konsol pəncərəsi açmasının qarşısını alır."""
    options: dict = {"cwd": str(DATA_ROOT), "env": env}
    if capture:
        options.update(
            {
                "capture_output": True,
                "text": True,
                "encoding": "utf-8",
                "errors": "replace",
            }
        )
    if os.name == "nt":
        startupinfo_cls = getattr(subprocess, "STARTUPINFO", None)
        if startupinfo_cls is not None:
            startupinfo = startupinfo_cls()
            startupinfo.dwFlags |= getattr(subprocess, "STARTF_USESHOWWINDOW", 0)
            startupinfo.wShowWindow = 0
            options["startupinfo"] = startupinfo
        options["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return options


def tool_command(script_name: str) -> list[str]:
    """Frozen exe-də alətlər exe-nin özü `--run-tool` rejimi ilə işlədilir."""
    if getattr(sys, "frozen", False):
        return [sys.executable, "--run-tool", script_name]
    return [python_executable(), str(TOOLS / script_name)]


def _run_tool(script: str, timeout: int, env: dict[str, str]) -> subprocess.CompletedProcess:
    cmd = tool_command(script)
    if getattr(sys, "frozen", False):
        logs = DATA_ROOT / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        log_path = logs / f"tool-{Path(script).stem}-{int(time.time() * 1000)}.log"
        child_env = dict(env)
        child_env["PANEL_TOOL_LOG"] = str(log_path)
        try:
            proc = subprocess.run(
                cmd, timeout=timeout, **_hidden_process_kwargs(child_env, capture=False)
            )
            text = (
                log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else ""
            )
            return subprocess.CompletedProcess(
                cmd, proc.returncode, text, text if proc.returncode != 0 else ""
            )
        finally:
            try:
                log_path.unlink()
            except OSError:
                pass
    return subprocess.run(cmd, timeout=timeout, **_hidden_process_kwargs(env, capture=True))


def run_update() -> dict:
    if not UPDATE_LOCK.acquire(blocking=False):
        return {"ok": False, "error": "Yeniləmə artıq gedir"}
    UPDATE_STATE["running"] = True
    UPDATE_STATE["last_started"] = time.time()
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    outputs: list[str] = []
    try:
        for script in ("fetch_all.py", "make_dashboard.py"):
            path = TOOLS / script
            if not path.exists():
                return {
                    "ok": False,
                    "error": f"{script} tapılmadı",
                    "output": "\n".join(outputs)[-2000:],
                }
            proc = _run_tool(script, 300, env)
            outputs.append(proc.stdout.strip())
            if proc.returncode != 0:
                return {
                    "ok": False,
                    "error": (proc.stderr or proc.stdout)[-800:],
                    "output": "\n".join(outputs)[-2000:],
                }
        for script in ("notify_telegram.py", "notify_deadlines.py", "telegram_bot.py"):
            path = TOOLS / script
            if not path.exists():
                continue
            try:
                proc = _run_tool(script, 120, env)
                outputs.append(proc.stdout.strip())
            except Exception as exc:  # noqa: BLE001 - bildiriş yeniləməni bloklamır
                outputs.append(f"{script}: {type(exc).__name__}: {exc}")
        UPDATE_STATE["last_finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
        return {
            "ok": True,
            "output": "\n".join(outputs)[-2000:],
            "finished": UPDATE_STATE["last_finished"],
        }
    except Exception as exc:  # noqa: BLE001 - səbəb istifadəçiyə göstərilir
        return {
            "ok": False,
            "error": f"{type(exc).__name__}: {exc}",
            "output": "\n".join(outputs)[-2000:],
        }
    finally:
        UPDATE_STATE["running"] = False
        UPDATE_LOCK.release()


@router.post("/update")
async def update(request: Request):
    if request.headers.get("x-panel-action") != "update":
        raise HTTPException(status_code=403, detail="X-Panel-Action: update lazımdır")
    origin = request.headers.get("origin")
    if origin and origin not in settings.update_origins:
        raise HTTPException(status_code=403, detail="origin icazə vermir")
    if UPDATE_STATE["running"]:
        raise HTTPException(status_code=409, detail="Yeniləmə artıq gedir")
    if time.time() - UPDATE_STATE["last_started"] < settings.update_min_interval:
        raise HTTPException(status_code=429, detail="Yeniləmə çox tez-tez")
    return await asyncio.to_thread(run_update)
