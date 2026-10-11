# Registers a scheduled task that starts the backend whenever this Windows user logs on.
# Run once:  powershell -ExecutionPolicy Bypass -File deploy\install-autostart.ps1
$script = (Resolve-Path (Join-Path $PSScriptRoot "start-backend.ps1")).Path
$action = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$script`""
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
Register-ScheduledTask -TaskName "MediaAuth Backend" -Action $action -Trigger $trigger `
    -Settings $settings -Description "Media Authenticity Verification backend on port 8000" -Force | Out-Null
"Registered 'MediaAuth Backend' (starts at logon)."
