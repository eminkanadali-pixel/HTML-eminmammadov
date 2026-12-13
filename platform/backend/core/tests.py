# -*- coding: utf-8 -*-
from unittest.mock import patch

from django.test import TestCase, override_settings

from core.tasks import ping
from core.views import check_database


@override_settings(ALLOWED_HOSTS=["testserver", "localhost", "127.0.0.1"])
class HealthTests(TestCase):
    @patch("core.views.check_redis", return_value=True)
    def test_health_ok(self, mocked_redis):
        response = self.client.get("/api/health/")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["service"], "platform-backend")
        self.assertEqual(data["checks"], {"database": "ok", "redis": "ok"})
        mocked_redis.assert_called_once()

    @patch("core.views.check_redis", return_value=False)
    def test_health_degraded_when_redis_down(self, mocked_redis):
        response = self.client.get("/api/health/")
        self.assertEqual(response.status_code, 503)
        data = response.json()
        self.assertEqual(data["status"], "degraded")
        self.assertEqual(data["checks"], {"database": "ok", "redis": "error"})

    def test_health_rejects_post(self):
        response = self.client.post("/api/health/")
        self.assertEqual(response.status_code, 405)

    def test_database_connection(self):
        self.assertTrue(check_database())

    def test_admin_login_page(self):
        response = self.client.get("/admin/login/")
        self.assertEqual(response.status_code, 200)


@override_settings(ALLOWED_HOSTS=["testserver", "localhost", "127.0.0.1"])
class TaskTests(TestCase):
    def test_ping_task(self):
        self.assertEqual(ping(), "pong")
