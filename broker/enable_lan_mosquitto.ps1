# Run this script in PowerShell as Administrator to allow the Raspberry Pi Pico W
# on Wi-Fi to connect to Mosquitto on port 1883 over the LAN (10.52.22.234).

$confPath = "C:\Program Files\mosquitto\mosquitto.conf"
if (-not (Test-Path $confPath)) {
    Write-Error "Mosquitto config not found at $confPath"
    exit 1
}

$content = Get-Content $confPath -Raw
if ($content -notmatch '(?m)^\s*listener\s+1883') {
    Add-Content -Path $confPath -Value "`r`nlistener 1883`r`nallow_anonymous true"
    Write-Host "[OK] Updated $confPath with listener 1883 and allow_anonymous true"
} else {
    Write-Host "[OK] $confPath already has listener 1883 configured"
}

if (-not (Get-NetFirewallRule -DisplayName "Mosquitto MQTT 1883" -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule -DisplayName "Mosquitto MQTT 1883" -Direction Inbound -Protocol TCP -LocalPort 1883 -Action Allow | Out-Null
    Write-Host "[OK] Added Windows Firewall inbound rule for TCP port 1883"
} else {
    Write-Host "[OK] Firewall rule 'Mosquitto MQTT 1883' already exists"
}

Restart-Service mosquitto
Write-Host "[OK] Restarted mosquitto service. Testing LAN port 1883..."
Get-NetTCPConnection -LocalPort 1883 | Select-Object LocalAddress, LocalPort, State

