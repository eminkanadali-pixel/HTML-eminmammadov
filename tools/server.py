# -*- coding: utf-8 -*-
"""
Lokal server + JSON API.
Panel.html-i beraber edir, axtaris/filtr API-si verir, "Yenile" duymesini isledir.

    python tools/server.py            # http://127.0.0.1:8765
    python tools/server.py --lan      # telefondan da giris (eyni Wi-Fi)
"""
import json
import os
import socket
import sys
import threading
import subprocess
import hmac
import secrets
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.cookies import SimpleCookie
from urllib.parse import urlparse, parse_qs
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
sys.path.insert(0, TOOLS)

from common import SERVER_TOKEN_PATH, parse_int  # noqa: E402
from db import DB  # noqa: E402

PORT = 8765
UPDATE_LOCK = threading.Lock()
STATE = {"running": False, "last_started": "", "last_finished": "", "error": ""}
AUTH = {"lan": False, "token": ""}
RATE_LOCK = threading.Lock()
RATE = {}


def load_or_create_token():
    env = os.environ.get("PANEL_TOKEN", "").strip()
    if env:
        return env, "env"
    try:
        if os.path.exists(SERVER_TOKEN_PATH):
            with open(SERVER_TOKEN_PATH, encoding="utf-8") as f:
                token = f.read().strip()
            if token:
                return token, "file"
    except Exception:
        pass
    token = secrets.token_urlsafe(24)
    os.makedirs(os.path.dirname(SERVER_TOKEN_PATH), exist_ok=True)
    with open(SERVER_TOKEN_PATH, "w", encoding="utf-8") as f:
        f.write(token)
    return token, "generated"


def rate_ok(key, limit, window):
    now = time.time()
    with RATE_LOCK:
        q = RATE.setdefault(key, [])
        q[:] = [t for t in q if now - t < window]
        if len(q) >= limit:
            return False
        q.append(now)
        return True


def origin_ok(headers, host):
    origin = headers.get("Origin")
    if not origin:
        return True
    return origin in ("http://" + host, "https://" + host)


def run_update():
    """fetch_all.py + make_dashboard.py ardicil isledir."""
    with UPDATE_LOCK:
        STATE["running"] = True
        STATE["last_started"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        STATE["error"] = ""
        out = []
        try:
            for script in ("fetch_all.py", "make_dashboard.py", "make_site.py"):
                env = dict(os.environ)
                env["PYTHONIOENCODING"] = "utf-8"
                env["PYTHONUTF8"] = "1"
                p = subprocess.run([sys.executable, os.path.join(TOOLS, script)],
                                   capture_output=True, text=True, timeout=300,
                                   encoding="utf-8", errors="replace", env=env)
                out.append(p.stdout.strip())
                if p.returncode != 0:
                    STATE["error"] = (p.stderr or p.stdout)[-400:]
                    break
        except Exception as e:
            STATE["error"] = "%s: %s" % (type(e).__name__, e)
        finally:
            STATE["running"] = False
            STATE["last_finished"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return {"ok": not STATE["error"], "error": STATE["error"],
                "output": "\n".join(out)[-1500:], "finished": STATE["last_finished"]}


class Handler(BaseHTTPRequestHandler):
    server_version = "PanelServer/2.0"

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else str(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
        self.end_headers()
        try:
            self.wfile.write(data)
        except Exception:
            pass

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False),
                   "application/json; charset=utf-8")

    def _authorized(self):
        if not AUTH["lan"]:
            return True
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
        except Exception:
            pass
        val = cookie.get("panel_token").value if "panel_token" in cookie else ""
        return bool(val) and hmac.compare_digest(str(val), str(AUTH["token"]))

    def _unauthorized(self):
        qs = parse_qs(urlparse(self.path).query)
        tok = (qs.get("token") or [""])[0]
        if AUTH["lan"] and tok and hmac.compare_digest(tok, str(AUTH["token"])):
            self.send_response(302)
            self.send_header("Location", "/")
            self.send_header("Set-Cookie",
                             "panel_token=%s; HttpOnly; SameSite=Lax; Path=/" % AUTH["token"])
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if self.path.startswith("/api/"):
            self._json({"ok": False, "error": "giris tokeni lazimdir"}, 401)
        else:
            body = ("<!doctype html><meta charset='utf-8'>"
                    "<h3>Giris tokeni lazimdir</h3>"
                    "<p>Server URL-indeki <code>?token=...</code> istifade edin.</p>")
            self._send(401, body, "text/html; charset=utf-8")

    def _origin_ok(self):
        return origin_ok(self.headers, self.headers.get("Host", ""))

    def do_GET(self):
        try:
            self._do_GET()
        except Exception as e:
            try:
                self._json({"ok": False, "error": "server xetasi: %s" % type(e).__name__}, 500)
            except Exception:
                pass

    def _do_GET(self):
        if not self._authorized():
            self._unauthorized()
            return
        u = urlparse(self.path)
        path = u.path
        qs = parse_qs(u.query)

        if path.startswith("/api/") and not rate_ok(
                "get:" + str(self.client_address[0]), 240, 60):
            self._json({"ok": False, "error": "cox sorgu"}, 429)
            return

        if path in ("/", "/panel", "/panel.html", "/Panel.html"):
            fp = os.path.join(ROOT, "Panel.html")
            if not os.path.exists(fp):
                self._send(500, "Panel.html yoxdur", "text/plain")
                return
            with open(fp, "rb") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
            return

        if path == "/api/health":
            self._json({"ok": True, "update_running": STATE["running"],
                        "last_finished": STATE["last_finished"],
                        "error": STATE["error"]})
            return

        if path in ("/api/counts", "/api/stats", "/api/items"):
            db = DB().init()
            try:
                cfg = {}
                cfg_path = os.path.join(ROOT, "data", "config.json")
                if os.path.exists(cfg_path):
                    with open(cfg_path, encoding="utf-8") as f:
                        cfg = json.load(f)
                if path == "/api/counts":
                    self._json({"ok": True, "counts": db.counts(),
                                "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
                                "city": cfg.get("city", "")})
                elif path == "/api/stats":
                    self._json({"ok": True, "counts": db.counts(),
                                "stats": db.stats(14), "runs": db.run_history(6)})
                else:
                    kind = (qs.get("kind") or ["all"])[0]
                    q = (qs.get("q") or [""])[0]
                    hours = parse_int((qs.get("hours") or ["0"])[0], 0, 0, 24 * 365)
                    limit = parse_int((qs.get("limit") or ["300"])[0], 300, 1, 2000)
                    offset = parse_int((qs.get("offset") or ["0"])[0], 0, 0, 10 ** 9)
                    items = db.query(kind=kind, q=q, hours=hours or None,
                                     only_new=bool(qs.get("new")),
                                     only_star=bool(qs.get("star")),
                                     only_status=bool(qs.get("status")),
                                     limit=limit + 1, offset=offset)
                    has_more = len(items) > limit
                    items = items[:limit]
                    self._json({"ok": True, "items": items, "counts": db.counts(),
                                "has_more": has_more})
            finally:
                db.close()
            return

        self._json({"ok": False, "error": "not found"}, 404)

    def do_POST(self):
        try:
            self._do_POST()
        except Exception as e:
            try:
                self._json({"ok": False, "error": "server xetasi: %s" % type(e).__name__}, 500)
            except Exception:
                pass

    def _do_POST(self):
        if not self._authorized():
            self._unauthorized()
            return
        if not self._origin_ok():
            self._json({"ok": False, "error": "origin icaze vermir"}, 403)
            return
        ip = str(self.client_address[0])
        if not rate_ok("post:" + ip, 60, 60):
            self._json({"ok": False, "error": "cox sorgu"}, 429)
            return

        u = urlparse(self.path)
        length = parse_int(self.headers.get("Content-Length"), 0, 0, 1024 * 1024)
        raw = self.rfile.read(length) if length else b"{}"

        if u.path == "/api/update":
            if self.headers.get("X-Panel-Action") != "update":
                self._json({"ok": False, "error": "X-Panel-Action lazimdir"}, 403)
                return
            if not rate_ok("update:" + ip, 1, 30):
                self._json({"ok": False, "error": "yenileme cox tez-tez"}, 429)
                return
            if STATE["running"]:
                self._json({"ok": False, "error": "Yeniləmə artıq gedir..."}, 409)
                return
            self._json(run_update())
            return

        if u.path == "/api/state":
            if "application/json" not in (self.headers.get("Content-Type") or ""):
                self._json({"ok": False, "error": "application/json lazimdir"}, 415)
                return
            try:
                data = json.loads(raw.decode("utf-8"))
            except Exception:
                self._json({"ok": False, "error": "bad json"}, 400)
                return
            uid = str(data.get("uid") or "")[:64]
            field = data.get("field")
            value = str(data.get("value") or "1")[:100]
            if not uid or field not in ("star", "read", "status"):
                self._json({"ok": False, "error": "uid/field lazimdir"}, 400)
                return
            db = DB().init()
            try:
                db.set_state(uid, field, value)
            finally:
                db.close()
            self._json({"ok": True})
            return

        self._json({"ok": False, "error": "not found"}, 404)




def lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def main():
    use_lan = "--lan" in sys.argv
    AUTH["lan"] = use_lan
    token_src = ""
    if use_lan:
        AUTH["token"], token_src = load_or_create_token()
    port = parse_int(os.environ.get("PANEL_PORT"), PORT, 1, 65535)
    host = "0.0.0.0" if use_lan else "127.0.0.1"
    srv = ThreadingHTTPServer((host, port), Handler)
    print("=" * 58)
    print(" PANEL SERVER isleyir")
    print("   Komputerden : http://127.0.0.1:%d" % port)
    if use_lan:
        print("   Telefondan  : http://%s:%d/?token=%s" % (lan_ip(), port, AUTH["token"]))
        print("   Token menbeyi: %s" % token_src)
    print("   Dayandirmaq : Ctrl+C")
    print("=" * 58)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dayandi.")
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
