import os
import shutil
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import ai_service
from app.main import app
from app.services import items as repo

client = TestClient(app)

_TMP = tempfile.mkdtemp(prefix="panel-app-ai-test-")


def tearDownModule():
    shutil.rmtree(_TMP, ignore_errors=True)


class AiEndpointTests(unittest.TestCase):
    def setUp(self):
        self._saved = {
            key: os.environ.get(key)
            for key in ("PANEL_APP_DB", "PANEL_APP_AUTH_FILE", "PANEL_APP_PASSWORD")
        }
        os.environ["PANEL_APP_DB"] = os.path.join(_TMP, f"ai-{self.id()}.db")
        os.environ["PANEL_APP_AUTH_FILE"] = os.path.join(_TMP, "no-auth.json")
        os.environ.pop("PANEL_APP_PASSWORD", None)
        conn = ai_service._cache_conn()
        try:
            conn.execute("DELETE FROM ai_cache")
            conn.commit()
        finally:
            conn.close()

    def tearDown(self):
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def test_status_when_ollama_is_down(self):
        with patch.object(ai_service, "list_models", return_value=[]):
            r = client.get("/api/ai/status")
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.json()["available"])

    def test_status_picks_preferred_model(self):
        with patch.object(
            ai_service,
            "list_models",
            return_value=["other:latest", "qwen2.5-coder:1.5b"],
        ):
            r = client.get("/api/ai/status")
        data = r.json()
        self.assertTrue(data["available"])
        self.assertEqual(data["model"], "qwen2.5-coder:1.5b")

    def test_general_model_preferred_over_coder(self):
        with patch.object(
            ai_service,
            "list_models",
            return_value=["qwen2.5-coder:1.5b", "qwen2.5:3b"],
        ):
            r = client.get("/api/ai/status")
        self.assertEqual(r.json()["model"], "qwen2.5:3b")

    def test_analyze_uses_cache(self):
        with (
            patch.object(ai_service, "list_models", return_value=["qwen2.5-coder:1.5b"]),
            patch.object(ai_service, "generate_text", return_value="Xülasə mətni") as gen,
        ):
            first = client.post(
                "/api/ai/analyze",
                json={"mode": "summary", "kind": "jobs_az", "title": "Python backend"},
            )
            second = client.post(
                "/api/ai/analyze",
                json={"mode": "summary", "kind": "jobs_az", "title": "Python backend"},
            )
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json()["text"], "Xülasə mətni")
        self.assertFalse(first.json()["cached"])
        self.assertTrue(second.json()["cached"])
        self.assertEqual(gen.call_count, 1)

    def test_analyze_returns_503_when_ollama_down(self):
        with patch.object(ai_service, "list_models", return_value=[]):
            r = client.post("/api/ai/analyze", json={"title": "Xəbər başlığı"})
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.json()["error"]["code"], "ai_unavailable")

    def test_analyze_validates_title(self):
        r = client.post("/api/ai/analyze", json={"title": ""})
        self.assertEqual(r.status_code, 422)

    def test_apply_prompt_language(self):
        remote = ai_service.build_analyze_prompt(
            {"mode": "apply", "kind": "jobs_remote", "title": "Python dev"}
        )
        local = ai_service.build_analyze_prompt(
            {"mode": "apply", "kind": "jobs_az", "title": "Python tərtibatçı"}
        )
        self.assertIn("İngilis", remote)
        self.assertIn("Azərbaycan", local)

    def test_digest_returns_summary(self):
        rows = [
            {"uid": "u1", "kind": "news_tech", "title": "Yeni AI modeli", "source": "Verge"},
            {"uid": "u2", "kind": "jobs_remote", "title": "Python backend", "source": "RemoteOK"},
        ]
        with (
            patch.object(repo, "query_items", return_value=rows),
            patch.object(ai_service, "list_models", return_value=["qwen2.5-coder:1.5b"]),
            patch.object(ai_service, "generate_text", return_value="- Xülasə bülleti"),
        ):
            r = client.post("/api/ai/digest", json={"hours": 24, "kind": "all"})
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["text"], "- Xülasə bülleti")
        self.assertEqual(data["items"], 2)

    def test_digest_empty_items(self):
        with patch.object(repo, "query_items", return_value=[]):
            r = client.post("/api/ai/digest", json={"hours": 24})
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r.json()["error"]["code"], "ai_empty")


if __name__ == "__main__":
    unittest.main()
