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
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
sys.path.insert(0, TOOLS)

from db import DB  # noqa: E402

PORT = 8765
UPDATE_LOCK = threading.Lock()
STATE = {"running": False, "last_started": "", "last_finished": "", "error": ""}


def run_update():
    """fetch_all.py + make_dashboard.py ardicil isledir."""
    with UPDATE_LOCK:
        STATE["running"] = True
        STATE["last_started"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        STATE["error"] = ""
        out = []
        try:
            for script in ("fetch_all.py", "make_dashboard.py"):
                p = subprocess.run([sys.executable, os.path.join(TOOLS, script)],
                                   capture_output=True, text=True, timeout=300)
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
    server_version = "PanelServer/1.0"

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else str(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(data)
        except Exception:
            pass

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False),
                   "application/json; charset=utf-8")

    def do_GET(self):
        u = urlparse(self.path)
        path = u.path
        qs = parse_qs(u.query)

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
                    hours = int((qs.get("hours") or ["0"])[0] or 0)
                    limit = min(int((qs.get("limit") or ["300"])[0] or 300), 2000)
                    offset = int((qs.get("offset") or ["0"])[0] or 0)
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
        u = urlparse(self.path)
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"

        if u.path == "/api/update":
            if STATE["running"]:
                self._json({"ok": False, "error": "Yeniləmə artıq gedir..."}, 409)
                return
            self._json(run_update())
            return

        if u.path == "/api/state":
            try:
                data = json.loads(raw.decode("utf-8"))
            except Exception:
                self._json({"ok": False, "error": "bad json"}, 400)
                return
            uid, field = data.get("uid"), data.get("field")
            if not uid or field not in ("star", "read", "status"):
                self._json({"ok": False, "error": "uid/field lazimdir"}, 400)
                return
            db = DB().init()
            db.set_state(uid, field, data.get("value", "1"))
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
    host = "0.0.0.0" if use_lan else "127.0.0.1"
    srv = ThreadingHTTPServer((host, PORT), Handler)
    print("=" * 58)
    print(" PANEL SERVER isleyir")
    print("   Komputerden : http://127.0.0.1:%d" % PORT)
    if use_lan:
        print("   Telefondan  : http://%s:%d   (eyni Wi-Fi)" % (lan_ip(), PORT))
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
