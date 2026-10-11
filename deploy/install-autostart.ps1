# Registers a scheduled task that starts the backend whenever this Windows user logs on.
# Run once:  powershell -ExecutionPolicy Bypass -File deploy\install-autostart.ps1
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
# pythonw: no console window, so nothing can "close" it; run_backend.py restarts uvicorn if it exits
$action = New-ScheduledTaskAction -Execute "$root\backend\.venv\Scripts\pythonw.exe" `
    -Argument "`"$root\deploy\run_backend.py`"" -WorkingDirectory "$root\backend"
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
Register-ScheduledTask -TaskName "MediaAuth Backend" -Action $action -Trigger $trigger `
    -Settings $settings -Description "Media Authenticity Verification backend on port 8000" -Force | Out-Null
"Registered 'MediaAuth Backend' (starts at logon)."
