# -*- coding: utf-8 -*-
import os
import unittest
from unittest import mock

import _helpers  # noqa: F401
import server


class FakeHandler:
    def __init__(self, headers):
        self.headers = headers


class ServerSecurityTests(unittest.TestCase):
    def tearDown(self):
        server.AUTH.update({"lan": False, "token": ""})
        server.RATE.clear()

    def test_origin_ok(self):
        host = "127.0.0.1:8765"
        self.assertTrue(server.origin_ok({}, host))
        self.assertTrue(server.origin_ok({"Origin": "http://" + host}, host))
        self.assertFalse(server.origin_ok({"Origin": "http://evil.test"}, host))

    def test_rate_limit(self):
        server.RATE.clear()
        self.assertTrue(server.rate_ok("k", 2, 60))
        self.assertTrue(server.rate_ok("k", 2, 60))
        self.assertFalse(server.rate_ok("k", 2, 60))

    def test_env_token(self):
        with mock.patch.dict(os.environ, {"PANEL_TOKEN": "secret-token"}):
            token, source = server.load_or_create_token()
        self.assertEqual(token, "secret-token")
        self.assertEqual(source, "env")

    def test_cookie_auth(self):
        server.AUTH.update({"lan": True, "token": "secret"})
        good = FakeHandler({"Cookie": "panel_token=secret"})
        bad = FakeHandler({"Cookie": "panel_token=wrong"})
        none = FakeHandler({})
        self.assertTrue(server.Handler._authorized(good))
        self.assertFalse(server.Handler._authorized(bad))
        self.assertFalse(server.Handler._authorized(none))
        server.AUTH["lan"] = False
        self.assertTrue(server.Handler._authorized(none))


if __name__ == "__main__":
    unittest.main()
