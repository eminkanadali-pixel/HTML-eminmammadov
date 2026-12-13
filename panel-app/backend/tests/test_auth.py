import os
import unittest

from fastapi.testclient import TestClient

from app import auth
from app import main as main_module
from app.main import app

PASSWORD = "s3cret-pass"


class AuthTests(unittest.TestCase):
    def setUp(self):
        self._old = os.environ.get("PANEL_APP_PASSWORD")
        os.environ["PANEL_APP_PASSWORD"] = PASSWORD
        main_module.LOGIN_ATTEMPTS.clear()
        self.client = TestClient(app)

    def tearDown(self):
        if self._old is None:
            os.environ.pop("PANEL_APP_PASSWORD", None)
        else:
            os.environ["PANEL_APP_PASSWORD"] = self._old
        main_module.LOGIN_ATTEMPTS.clear()

    def test_status_requires_auth(self):
        r = self.client.get("/api/auth/status")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["required"])
        self.assertFalse(r.json()["authenticated"])

    def test_api_blocked_without_session(self):
        r = self.client.get("/api/counts")
        self.assertEqual(r.status_code, 401)
        self.assertEqual(r.json()["detail"], "Giriş tələb olunur")

    def test_wrong_password_rejected(self):
        r = self.client.post("/api/auth/login", json={"password": "wrong"})
        self.assertEqual(r.status_code, 401)
        r = self.client.get("/api/counts")
        self.assertEqual(r.status_code, 401)

    def test_login_grants_access_and_logout_revokes(self):
        r = self.client.post("/api/auth/login", json={"password": PASSWORD})
        self.assertEqual(r.status_code, 200)
        self.assertIn(auth.COOKIE_NAME, r.cookies)
        r = self.client.get("/api/counts")
        self.assertEqual(r.status_code, 200)
        r = self.client.post("/api/auth/logout")
        self.assertEqual(r.status_code, 200)
        r = self.client.get("/api/counts")
        self.assertEqual(r.status_code, 401)

    def test_rate_limit_after_many_attempts(self):
        for _ in range(main_module.LOGIN_LIMIT):
            self.client.post("/api/auth/login", json={"password": "wrong"})
        r = self.client.post("/api/auth/login", json={"password": PASSWORD})
        self.assertEqual(r.status_code, 429)

    def test_session_token_tampering_rejected(self):
        token = auth.issue_session()
        self.assertTrue(auth.valid_session(token))
        self.assertFalse(auth.valid_session(token[:-2] + "xx"))
        self.assertFalse(auth.valid_session(""))
        self.assertFalse(auth.valid_session(None))

    def test_expired_session_rejected(self):
        token = auth.issue_session(ttl=-10)
        self.assertFalse(auth.valid_session(token))

    def test_password_hash_uses_pbkdf2(self):
        cred = auth.hash_password("another-pass")
        self.assertGreaterEqual(cred["iterations"], 100_000)
        self.assertEqual(len(cred["salt"]), 32)
        self.assertEqual(len(cred["hash"]), 64)


if __name__ == "__main__":
    unittest.main()
