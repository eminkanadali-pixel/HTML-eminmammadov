"""Login rate limiting (in-memory, IP əsaslı)."""

import time
from collections import deque

from .config import settings

LOGIN_WINDOW: int = settings.login_window
LOGIN_LIMIT: int = settings.login_limit
LOGIN_ATTEMPTS: dict[str, deque[float]] = {}


def login_allowed(ip: str) -> bool:
    now = time.time()
    bucket = LOGIN_ATTEMPTS.setdefault(ip, deque())
    while bucket and now - bucket[0] > LOGIN_WINDOW:
        bucket.popleft()
    if len(bucket) >= LOGIN_LIMIT:
        return False
    bucket.append(now)
    return True


def reset_login_attempts() -> None:
    LOGIN_ATTEMPTS.clear()
