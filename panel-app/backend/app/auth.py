"""Local authentication for the personal panel.

Prioritet:
1. PANEL_APP_PASSWORD env dəyişəni (plain, yalnız lokal istifadə üçün).
2. panel-app/data/auth.json (PBKDF2-SHA256 hash + salt).
Heç biri yoxdursa autentifikasiya tələb olunmur (lokal dev).

Sessiya: HMAC ilə imzalanmış stateless cookie (HttpOnly, SameSite=Lax).
"""

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data"
CRED_FILE = DATA / "auth.json"
SECRET_FILE = DATA / "session_secret"

COOKIE_NAME = "panel_session"
SESSION_TTL = 12 * 3600
PBKDF2_ITERATIONS = 200_000


def env_password() -> str:
    return os.environ.get("PANEL_APP_PASSWORD", "").strip()


def cred_file() -> Path:
    override = os.environ.get("PANEL_APP_AUTH_FILE", "").strip()
    return Path(override) if override else CRED_FILE


def load_credential():
    path = cred_file()
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return None
    if not data.get("hash") or not data.get("salt"):
        return None
    return data


def auth_required() -> bool:
    return bool(env_password() or load_credential())


def hash_password(password: str) -> dict:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return {
        "salt": salt.hex(),
        "hash": digest.hex(),
        "iterations": PBKDF2_ITERATIONS,
        "updated": time.strftime("%Y-%m-%d %H:%M"),
    }


def save_password(password: str) -> None:
    path = cred_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(hash_password(password), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def clear_password() -> bool:
    path = cred_file()
    if path.exists():
        path.unlink()
        return True
    return False


def verify_password(password: str) -> bool:
    expected = env_password()
    if expected:
        return hmac.compare_digest(password, expected)
    cred = load_credential()
    if cred is None:
        return True
    try:
        salt = bytes.fromhex(cred["salt"])
        iterations = int(cred.get("iterations") or PBKDF2_ITERATIONS)
    except (KeyError, ValueError):
        return False
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(digest.hex(), str(cred["hash"]))


def _secret() -> bytes:
    env = os.environ.get("PANEL_APP_SECRET", "").strip()
    if env:
        return env.encode("utf-8")
    DATA.mkdir(parents=True, exist_ok=True)
    if not SECRET_FILE.exists():
        SECRET_FILE.write_text(secrets.token_hex(32), encoding="utf-8")
    return SECRET_FILE.read_text(encoding="utf-8").strip().encode("utf-8")


def _sign(payload: str) -> str:
    return hmac.new(_secret(), payload.encode("utf-8"), hashlib.sha256).hexdigest()


def issue_session(ttl: int = SESSION_TTL) -> str:
    payload = str(int(time.time()) + int(ttl))
    token = f"{payload}.{_sign(payload)}"
    return base64.urlsafe_b64encode(token.encode("utf-8")).decode("ascii")


def valid_session(token: str | None) -> bool:
    if not token:
        return False
    try:
        raw = base64.urlsafe_b64decode(token.encode("ascii")).decode("utf-8")
        payload, signature = raw.rsplit(".", 1)
        return bool(hmac.compare_digest(signature, _sign(payload))) and int(payload) > time.time()
    except (ValueError, TypeError, UnicodeDecodeError):
        return False
