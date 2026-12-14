"""Şəxsi Köməkçi 2.0 — masaüstü tətbiq (Windows, pywebview + FastAPI).

Proqram lokal FastAPI backend-i öz daxilində işlədir və mövcud `dist`
frontend-i native pəncərədə (WebView2) açır. İnternet yalnız "Yenilə"
düyməsi ilə mənbələri çəkəndə lazımdır.

Test üçün:  python launcher.py --check   (pəncərə açmadan serveri yoxlayır)
"""

from __future__ import annotations

import os
import socket
import sys
import threading
import time
import traceback
import urllib.error
import urllib.request
from pathlib import Path

APP_TITLE = "Şəxsi Köməkçi 2.0"
PREFERRED_PORT = 8795


def app_root() -> Path:
    """Layihə kökünü tapır (frozen exe üçün yuxarı qovluqları yoxlayır)."""
    env = os.environ.get("PANEL_ROOT", "").strip()
    if env:
        candidate = Path(env).resolve()
        if (candidate / "panel-app").is_dir():
            return candidate
    start = (
        Path(sys.executable if getattr(sys, "frozen", False) else __file__)
        .resolve()
        .parent
    )
    for base in (start, *start.parents):
        if (base / "panel-app" / "backend").is_dir() and (
            base / "panel-app" / "frontend" / "dist"
        ).is_dir():
            return base
    return start


def free_port(preferred: int = PREFERRED_PORT) -> int:
    for port in range(preferred, preferred + 60):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError("Boş port tapılmadı")


def read_log_path(root: Path) -> Path:
    return root / "panel-app" / "data" / "desktop.log"


def log(root: Path, message: str) -> None:
    try:
        path = read_log_path(root)
        path.parent.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y-%m-%d %H:%M:%S")
        with path.open("a", encoding="utf-8") as handle:
            handle.write(f"[{stamp}] {message}\n")
    except OSError:
        pass


def ensure_stdio(root: Path) -> None:
    """Windowed `.exe`-də stdout/stderr `None` olur; log faylına yönləndiririk."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    path = read_log_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = path.open("a", encoding="utf-8", buffering=1)
    if sys.stdout is None:
        sys.stdout = stream
    if sys.stderr is None:
        sys.stderr = stream


def wait_ready(url: str, timeout: float = 40.0) -> bool:
    deadline = time.time() + timeout
    health = f"{url}/api/health"
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(
                health, timeout=3
            ) as response:  # nosec - localhost
                if response.status == 200:
                    return True
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403):
                return True
        except OSError:
            pass
        time.sleep(0.25)
    return False


def configure_environment(root: Path, port: int) -> None:
    os.environ["PANEL_ROOT"] = str(root)
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    os.environ.setdefault("PYTHONUTF8", "1")
    origin = f"http://127.0.0.1:{port}"
    extra = ",".join(
        [
            origin,
            f"http://localhost:{port}",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:4173",
            "http://127.0.0.1:4173",
            "http://localhost:8780",
            "http://127.0.0.1:8780",
        ]
    )
    os.environ["PANEL_ALLOWED_ORIGINS"] = extra
    os.environ["PANEL_UPDATE_ORIGINS"] = extra
    backend = root / "panel-app" / "backend"
    if str(backend) not in sys.path:
        sys.path.insert(0, str(backend))


def show_error(root: Path, message: str) -> None:
    log(root, f"ERROR: {message}")
    try:
        import ctypes

        ctypes.windll.user32.MessageBoxW(0, message, APP_TITLE, 0x10)
    except Exception:  # noqa: BLE001 - GUI olmayan mühit
        print(message, file=sys.stderr)


def run(check_only: bool = False) -> int:
    root = app_root()
    ensure_stdio(root)
    log(root, f"start root={root} frozen={getattr(sys, 'frozen', False)}")
    for folder in (root / "data", root / "panel-app" / "data"):
        folder.mkdir(parents=True, exist_ok=True)
    dist_index = root / "panel-app" / "frontend" / "dist" / "index.html"
    if not dist_index.exists():
        show_error(
            root,
            "Frontend build tapılmadı:\n"
            f"{dist_index}\n\n"
            "Əvvəlcə panel-app\\frontend qovluğunda `npm run build` işlədin.",
        )
        return 1

    port = free_port()
    url = f"http://127.0.0.1:{port}"
    configure_environment(root, port)

    try:
        import uvicorn
        from app.main import app
    except Exception as exc:  # noqa: BLE001
        show_error(root, f"Backend yüklənmədi: {type(exc).__name__}: {exc}")
        return 1

    server = uvicorn.Server(
        uvicorn.Config(
            app,
            host="127.0.0.1",
            port=port,
            log_level="warning",
            access_log=False,
        )
    )
    thread = threading.Thread(target=server.run, name="panel-backend", daemon=True)
    thread.start()
    if not wait_ready(url):
        show_error(root, "Backend cavab vermədi (timeout).")
        return 1
    log(root, f"READY {url}")

    if check_only:
        print(f"READY {url}")
        server.should_exit = True
        thread.join(timeout=5)
        return 0

    try:
        import webview

        storage = root / "panel-app" / "data" / "webview"
        storage.mkdir(parents=True, exist_ok=True)
        webview.create_window(
            APP_TITLE,
            url,
            width=1320,
            height=880,
            min_size=(390, 640),
            background_color="#0b0f0e",
        )
        webview.start(private_mode=False, storage_path=str(storage))
    except Exception as exc:  # noqa: BLE001
        show_error(root, f"Pəncərə açılmadı: {type(exc).__name__}: {exc}")
        return 1
    finally:
        server.should_exit = True
        thread.join(timeout=5)
        log(root, "exit")
    return 0


def main() -> int:
    check_only = "--check" in sys.argv
    try:
        return run(check_only=check_only)
    except Exception as exc:  # noqa: BLE001
        root = app_root()
        log(root, "FATAL: " + traceback.format_exc())
        if not check_only:
            show_error(root, f"Proqram xətası: {type(exc).__name__}: {exc}")
        else:
            print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
