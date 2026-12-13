# -*- coding: utf-8 -*-
"""P0 health endpoint və yoxlama köməkçiləri."""
from datetime import datetime, timezone

import redis
from django.conf import settings
from django.db import connection
from django.views.decorators.cache import never_cache
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

VERSION = "0.1.0"


def check_database():
    try:
        connection.ensure_connection()
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        return True
    except Exception:
        return False


def check_redis():
    try:
        client = redis.Redis.from_url(
            settings.REDIS_URL,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
        return bool(client.ping())
    except Exception:
        return False


@never_cache
@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    db_ok = check_database()
    redis_ok = check_redis()
    ok = db_ok and redis_ok
    payload = {
        "status": "ok" if ok else "degraded",
        "service": "platform-backend",
        "version": VERSION,
        "environment": "development" if settings.DEBUG else "production",
        "time": datetime.now(timezone.utc).isoformat(),
        "checks": {
            "database": "ok" if db_ok else "error",
            "redis": "ok" if redis_ok else "error",
        },
    }
    return Response(payload, status=200 if ok else 503)
