"""Şəxsi Köməkçi 2.0 — tam müstəqil masaüstü tətbiq (pywebview + FastAPI).

İki rejim:
  * normal rejim — lokal FastAPI backend-i işlədir, frontend-i WebView2 pəncərəsində açır.
  * `--run-tool <script.py> [args]` — paketə daxil edilmiş yeniləmə skriptini (fetch_all,
    notify_telegram və s.) ayrıca Python olmadan exe-nin özü daxilində icra edir.

Frozen `.exe` bütün resursları (frontend, tools, ilkin data) öz içində daşıyır;
istifadəçi datası `%LOCALAPPDATA%\\SexsiKomekci` (və ya `PANEL_HOME`) altında saxlanılır.
Test:  SexsiKomekci.exe --check   (pəncərə açmadan serveri yoxlayır)
"""

from __future__ import annotations

import os
import runpy
import shutil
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
IS_FROZEN = bool(getattr(sys, "frozen", False))


def bundle_dir() -> Path:
    """PyInstaller-in açdığı resurs qovluğu (dev rejimində skript qovluğu)."""
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


def project_root() -> Path:
    """Layihə kökü (yalnız dev rejimi və köhnə quraşdırmalar üçün)."""
    env = os.environ.get("PANEL_ROOT", "").strip()
    if env:
        candidate = Path(env).resolve()
        if (candidate / "panel-app").is_dir():
            return candidate
    start = Path(sys.executable if IS_FROZEN else __file__).resolve().parent
    for base in (start, *start.parents):
        if (base / "panel-app" / "backend").is_dir() and (
            base / "panel-app" / "frontend" / "dist"
        ).is_dir():
            return base
    return start


def default_home() -> Path:
    env = os.environ.get("PANEL_HOME", "").strip()
    if env:
        return Path(env).resolve()
    if IS_FROZEN:
        local = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
        base = Path(local) if local else (Path.home() / ".local" / "share")
        return base / "SexsiKomekci"
    return project_root()


def log_path(home: Path) -> Path:
    return home / "logs" / "desktop.log" if IS_FROZEN else home / "panel-app" / "data" / "desktop.log"


def log(home: Path, message: str) -> None:
    try:
        path = log_path(home)
        path.parent.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y-%m-%d %H:%M:%S")
        with path.open("a", encoding="utf-8") as handle:
            handle.write(f"[{stamp}] {message}\n")
    except OSError:
        pass


def _copy_missing(src_root: Path, dst_root: Path) -> None:
    if not src_root.exists():
        return
    for source in src_root.rglob("*"):
        if not source.is_file():
            continue
        target = dst_root / source.relative_to(src_root)
        if target.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)


def seed_home(home: Path) -> None:
    """İlk açılışda paketdəki ilkin məlumatları istifadəçi qovluğuna köçürür."""
    for folder in (home / "data", home / "panel-app" / "data", home / "logs"):
        folder.mkdir(parents=True, exist_ok=True)
    seed = bundle_dir() / "seed"
    if seed.exists():
        _copy_missing(seed / "data", home / "data")
        _copy_missing(seed / "panel-app" / "data", home / "panel-app" / "data")
    config = home / "data" / "config.json"
    example = home / "data" / "config.example.json"
    if not config.exists() and example.exists():
        shutil.copy2(example, config)


def free_port(preferred: int = PREFERRED_PORT) -> int:
    for port in range(preferred, preferred + 60):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError("Boş port tapılmadı")


def _open_stdio(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = path.open("a", encoding="utf-8", buffering=1)
    if sys.stdout is None:
        sys.stdout = stream
    if sys.stderr is None:
        sys.stderr = stream


def ensure_stdio(home: Path) -> None:
    """Windowed `.exe`-də stdout/stderr `None` olur; log faylına yönləndiririk."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    _open_stdio(log_path(home))


def wait_ready(url: str, timeout: float = 40.0) -> bool:
    deadline = time.time() + timeout
    health = f"{url}/api/health"
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(health, timeout=3) as response:  # nosec - localhost
                if response.status == 200:
                    return True
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403):
                return True
        except OSError:
            pass
        time.sleep(0.25)
    return False


def configure_environment(
    root: Path,
    home: Path | None,
    port: int,
    dist_dir: Path,
    tools_dir: Path,
) -> None:
    if home is not None:
        os.environ["PANEL_HOME"] = str(home)
        os.environ["PANEL_DIST_DIR"] = str(dist_dir)
        os.environ["PANEL_TOOLS_DIR"] = str(tools_dir)
    else:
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
    if not IS_FROZEN:
        backend = root / "panel-app" / "backend"
        if str(backend) not in sys.path:
            sys.path.insert(0, str(backend))


def show_error(home: Path, message: str) -> None:
    log(home, f"ERROR: {message}")
    try:
        import ctypes

        ctypes.windll.user32.MessageBoxW(0, message, APP_TITLE, 0x10)
    except Exception:  # noqa: BLE001 - GUI olmayan mühit
        print(message, file=sys.stderr)


def run_tool_mode(argv: list[str]) -> int:
    """`--run-tool script.py [args]` — alət skriptini exe daxilində icra edir."""
    if not argv:
        return 2
    script_name = argv[0]
    root = project_root()
    if IS_FROZEN:
        home = default_home()
        seed_home(home)
        os.environ["PANEL_HOME"] = str(home)
        tools_dir = bundle_dir() / "seed" / "tools"
        os.environ["PANEL_TOOLS_DIR"] = str(tools_dir)
    else:
        home = default_home()
        tools_dir = root / "tools"
    override_log = os.environ.get("PANEL_TOOL_LOG", "").strip()
    if override_log:
        _force_stdio(Path(override_log))
    else:
        ensure_stdio(home)
    if str(tools_dir) not in sys.path:
        sys.path.insert(0, str(tools_dir))
    tool_path = tools_dir / script_name
    if not tool_path.exists():
        print(f"Alət tapılmadı: {tool_path}", file=sys.stderr)
        return 2
    old_argv = sys.argv
    sys.argv = [str(tool_path), *argv[1:]]
    try:
        runpy.run_path(str(tool_path), run_name="__main__")
        return 0
    except SystemExit as exc:
        code = exc.code
        if code is None:
            return 0
        return int(code) if isinstance(code, int) else 1
    except Exception:  # noqa: BLE001 - tam traceback loga yazılır
        traceback.print_exc()
        return 1
    finally:
        sys.argv = old_argv
        try:
            if sys.stdout is not None:
                sys.stdout.flush()
            if sys.stderr is not None:
                sys.stderr.flush()
        except OSError:
            pass


def _force_stdio(path: Path) -> None:
    """Alət rejimində çıxışı mütləq göstərilən log faylına yönləndirir."""
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = path.open("a", encoding="utf-8", buffering=1)
    sys.stdout = stream
    sys.stderr = stream


def run(check_only: bool = False) -> int:
    root = project_root()
    home = default_home()
    if IS_FROZEN:
        seed_home(home)
    ensure_stdio(home)
    log(home, f"start root={root} home={home} frozen={IS_FROZEN}")
    dist_dir = (
        bundle_dir() / "seed" / "frontend_dist"
        if IS_FROZEN
        else root / "panel-app" / "frontend" / "dist"
    )
    tools_dir = bundle_dir() / "seed" / "tools" if IS_FROZEN else root / "tools"
    dist_index = dist_dir / "index.html"
    if not dist_index.exists():
        show_error(
            home,
            "Frontend build tapılmadı:\n"
            f"{dist_index}\n\n"
            "Əvvəlcə panel-app\\frontend qovluğunda `npm run build` işlədin.",
        )
        return 1

    port = free_port()
    url = f"http://127.0.0.1:{port}"
    configure_environment(root, home if IS_FROZEN else None, port, dist_dir, tools_dir)

    try:
        import uvicorn

        from app.main import app
    except Exception as exc:  # noqa: BLE001
        show_error(home, f"Backend yüklənmədi: {type(exc).__name__}: {exc}")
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
        show_error(home, "Backend cavab vermədi (timeout).")
        return 1
    log(home, f"READY {url}")

    if check_only:
        print(f"READY {url}")
        server.should_exit = True
        thread.join(timeout=5)
        return 0

    try:
        import webview

        storage = (
            home / "webview" if IS_FROZEN else root / "panel-app" / "data" / "webview"
        )
        storage.mkdir(parents=True, exist_ok=True)
        webview.create_window(
            APP_TITLE,
            url,
            width=1320,
            height=880,
            min_size=(390, 640),
            background_color="#0a0716",
        )
        webview.start(private_mode=False, storage_path=str(storage))
    except Exception as exc:  # noqa: BLE001
        show_error(home, f"Pəncərə açılmadı: {type(exc).__name__}: {exc}")
        return 1
    finally:
        server.should_exit = True
        thread.join(timeout=5)
        log(home, "exit")
    return 0


def main() -> int:
    argv = sys.argv[1:]
    if "--run-tool" in argv:
        index = argv.index("--run-tool")
        return run_tool_mode(argv[index + 1 :])
    check_only = "--check" in argv
    try:
        return run(check_only=check_only)
    except Exception as exc:  # noqa: BLE001
        try:
            home = default_home()
            ensure_stdio(home)
            log(home, "FATAL: " + traceback.format_exc())
            if not check_only:
                show_error(home, f"Proqram xətası: {type(exc).__name__}: {exc}")
        except Exception:  # noqa: BLE001
            pass
        if check_only:
            print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
