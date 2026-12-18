"""Run the backend with no console window (started by pythonw.exe from the
'MediaAuth Backend' scheduled task). Output goes to backend/logs/server.log, and
uvicorn is restarted if it ever exits, so a crash never leaves the site down."""
import os
import socket
import sys
import time
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1] / "backend"
os.chdir(BACKEND)
sys.path.insert(0, str(BACKEND))
(BACKEND / "logs").mkdir(exist_ok=True)
sys.stdout = sys.stderr = open(BACKEND / "logs" / "server.log", "a", encoding="utf-8", buffering=1)


def port_in_use() -> bool:
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", 8000)) == 0


import uvicorn  # noqa: E402  (after stdout/stderr point at the log)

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
