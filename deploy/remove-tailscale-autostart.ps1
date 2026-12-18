# Stops Tailscale and prevents it starting at boot/logon. Needs administrator.
# The backend now runs on the college server (https://deepfake-api.pesuctf.online),
# so the Funnel tunnel to this laptop is no longer part of the request path.
#
# TO REVERT:  Set-Service Tailscale -StartupType Automatic
#             Start-Service Tailscale
#             Rename the .lnk.disabled file below back to .lnk
#             Then re-create the tunnel:  tailscale funnel --bg 8000

$ErrorActionPreference = 'Stop'
$lnk = "$env:ProgramData\Microsoft\Windows\Start Menu\Programs\Startup\Tailscale.lnk"

"=== 1. stop the service ==="
$svc = Get-Service -Name Tailscale -ErrorAction SilentlyContinue
if ($null -eq $svc) { "service not present - nothing to stop" }
elseif ($svc.Status -eq 'Stopped') { "already stopped" }
else { Stop-Service -Name Tailscale -Force; "stopped" }

"=== 2. set start type to Manual ==="
if ($null -ne $svc) { Set-Service -Name Tailscale -StartupType Manual; "StartType now Manual" }

"=== 3. disable the all-users startup shortcut ==="
if (Test-Path $lnk) { Rename-Item $lnk "$lnk.disabled" -Force; "renamed to Tailscale.lnk.disabled" }
elseif (Test-Path "$lnk.disabled") { "already disabled" }
else { "shortcut not found - nothing to disable" }

"=== 4. close the tray app ==="
$ipn = Get-Process -Name tailscale-ipn -ErrorAction SilentlyContinue
if ($ipn) { $ipn | Stop-Process -Force; "closed tailscale-ipn" } else { "tray app not running" }

"=== final state ==="
Get-Service -Name Tailscale -ErrorAction SilentlyContinue |
    Select-Object Name, Status, StartType | Format-Table -AutoSize
$left = Get-Process -Name *tailscale* -ErrorAction SilentlyContinue
if ($left) { "STILL RUNNING:"; $left | Select-Object Name, Id | Format-Table -AutoSize }
else { "no tailscale processes remain" }
"startup shortcut present: " + (Test-Path $lnk)
