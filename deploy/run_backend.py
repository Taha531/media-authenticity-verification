"""Run the backend with no console window (started by pythonw.exe from the
'MediaAuth Backend' scheduled task). Output goes to backend/logs/server.log, and
uvicorn is restarted if it ever exits, so a crash never leaves the site down."""
import json
import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1] / "backend"
os.chdir(BACKEND)
sys.path.insert(0, str(BACKEND))
(BACKEND / "logs").mkdir(exist_ok=True)
sys.stdout = sys.stderr = open(BACKEND / "logs" / "server.log", "a", encoding="utf-8", buffering=1)

TAILSCALE = next((p for p in (r"C:\Program Files\Tailscale\tailscale.exe",
                              r"C:\Program Files (x86)\Tailscale\tailscale.exe")
                  if Path(p).exists()), "tailscale")


def port_in_use() -> bool:
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", 8000)) == 0


def ensure_funnel(port: int = 8000, wait_s: int = 240) -> None:
    """After a reboot this task restarts the backend, but the Tailscale Funnel that
    exposes it to the Vercel site does not always come back. Wait for Tailscale to
    connect, then (re)assert the funnel so the public API address is restored."""
    deadline = time.time() + wait_s
    while time.time() < deadline:
        state = None
        try:
            out = subprocess.run([TAILSCALE, "status", "--json"],
                                 capture_output=True, text=True, timeout=15).stdout
            state = json.loads(out).get("BackendState") if out else None
        except Exception as e:
            print("funnel: tailscale status failed:", repr(e), flush=True)
        if state == "Running":
            try:
                r = subprocess.run([TAILSCALE, "funnel", "--bg", str(port)],
                                   capture_output=True, text=True, timeout=30)
                print(time.strftime("%H:%M:%S"), "funnel ensured:",
                      (r.stdout or r.stderr or "").strip()[:200], flush=True)
            except Exception as e:
                print("funnel: enable failed:", repr(e), flush=True)
            return
        time.sleep(5)
    print("funnel: Tailscale not Running after", wait_s, "s — log in via the tray app", flush=True)


import uvicorn  # noqa: E402  (after stdout/stderr point at the log)

threading.Thread(target=ensure_funnel, daemon=True).start()

while True:
    if port_in_use():                 # another copy is already serving
        time.sleep(30)
        continue
    print(time.strftime("%Y-%m-%d %H:%M:%S"), "starting backend", flush=True)
    try:
        uvicorn.run("app.main:app", host="127.0.0.1", port=8000)
    except BaseException as e:        # includes SystemExit from uvicorn
        print("backend stopped:", repr(e), flush=True)
    time.sleep(3)
