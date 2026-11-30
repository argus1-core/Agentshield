"""
Custos desktop launcher.

Double-click entry point used by the standalone executables (and by
``custos app``): starts the gateway, then opens the dashboard in its own
app window (Edge / Chrome ``--app`` mode when available, else the default
browser). If Custos is already running on the port, it just opens it.
"""
import argparse
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from typing import List, Optional

import httpx

from custos import __version__
from custos.compat import env, migrate_legacy_data

DEFAULT_PORT = 8765


def _force_utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def _port_free(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.2)
        return s.connect_ex((host, port)) != 0


def _is_custos(host: str, port: int) -> bool:
    try:
        r = httpx.get(f"http://{host}:{port}/health", timeout=1.0)
        return r.status_code == 200 and r.json().get("proxy") == "Custos"
    except Exception:
        return False


def _browser_candidates() -> List[str]:
    names = ["msedge", "chrome", "google-chrome", "chromium", "chromium-browser", "brave", "brave-browser"]
    found = [p for p in (shutil.which(n) for n in names) if p]
    if sys.platform == "win32":
        bases = [os.environ.get(k, "") for k in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA")]
        rels = [r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe",
                r"BraveSoftware\Brave-Browser\Application\brave.exe"]
        found += [os.path.join(b, r) for b in bases if b for r in rels if os.path.exists(os.path.join(b, r))]
    elif sys.platform == "darwin":
        for app in ("Google Chrome", "Microsoft Edge", "Brave Browser", "Chromium"):
            exe = f"/Applications/{app}.app/Contents/MacOS/{app}"
            if os.path.exists(exe):
                found.append(exe)
    return found


def open_app_window(url: str) -> str:
    """Open the dashboard as a chromeless app window if possible. Returns how it was opened."""
    for exe in _browser_candidates():
        try:
            subprocess.Popen([exe, f"--app={url}", "--window-size=1440,900"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return "app window"
        except OSError:
            continue
    webbrowser.open(url)
    return "default browser"


def main(argv: Optional[List[str]] = None) -> None:
    _force_utf8()
    if migrate_legacy_data():
        print("Copied your AgentShield data from ~/.agentshield to ~/.custos.", file=sys.stderr)
    parser = argparse.ArgumentParser(prog="custos-app", description="Start Custos and open the dashboard.")
    parser.add_argument("--host", default=env("HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(env("PORT", str(DEFAULT_PORT))))
    parser.add_argument("--no-browser", action="store_true", help="Start the gateway without opening a window")
    args = parser.parse_args(argv)

    host, port = args.host, args.port
    if not _port_free(host, port):
        if _is_custos(host, port):
            url = f"http://{host}:{port}/dashboard"
            print(f"Custos is already running. Opening {url}")
            if not args.no_browser:
                open_app_window(url)
            return
        for candidate in range(port + 1, port + 50):
            if _port_free(host, candidate):
                print(f"Port {port} is busy, using {candidate} instead.")
                port = candidate
                break

    import uvicorn
    from custos.config import ShieldConfig
    from custos.proxy.server import create_app

    cfg = ShieldConfig.from_env()
    cfg.host, cfg.port = host, port
    if host not in ("127.0.0.1", "localhost", "::1") and not cfg.access_token:
        import secrets
        cfg.access_token = secrets.token_urlsafe(24)
    server = uvicorn.Server(uvicorn.Config(create_app(cfg), host=host, port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    deadline = time.time() + 20
    while not server.started and thread.is_alive() and time.time() < deadline:
        time.sleep(0.05)
    if not server.started:
        print("Custos failed to start. See the error above.")
        sys.exit(1)

    base = f"http://{host}:{port}"
    line = "-" * 60
    print(f"\n{line}\n  Custos {__version__} is running\n{line}")
    login = f"{base}/dashboard" + (f"?token={cfg.access_token}" if cfg.access_token else "")
    print(f"  Dashboard          {login}")
    if cfg.access_token:
        print(f"  Access token       {cfg.access_token}")
    print(f"  OpenAI base URL    {base}/v1")
    print(f"  Anthropic base URL {base}   (ANTHROPIC_BASE_URL)")
    print(f"{line}\n  Keep this window open while you use it.")
    print("  Close it or press Ctrl+C to stop Custos.\n")

    if not args.no_browser:
        how = open_app_window(login)
        print(f"  Dashboard opened in your {how}.\n")

    try:
        while thread.is_alive():
            thread.join(0.5)
    except KeyboardInterrupt:
        print("Stopping Custos...")
        server.should_exit = True
        thread.join(5)


if __name__ == "__main__":
    main()
