# Starts the analysis backend (FastAPI on 127.0.0.1:8000). Run at every Windows logon by
# the "MediaAuth Backend" scheduled task (see install-autostart.ps1); safe to run by hand.
$backend = (Resolve-Path (Join-Path $PSScriptRoot "..\backend")).Path
Set-Location $backend
New-Item -ItemType Directory -Force "$backend\logs" | Out-Null
# Already running? Then do nothing.
if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) { exit 0 }
& "$backend\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 *>> "$backend\logs\server.log"
