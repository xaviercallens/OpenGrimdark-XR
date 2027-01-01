<#
.SYNOPSIS
    Lance le serveur Web local LAN (0.0.0.0:8080) pour jouer à OpenGrimdark 2D/3D/WebXR
    depuis un mobile, une tablette ou le navigateur du Meta Quest 3S sur le Wi-Fi local.
#>
[CmdletBinding()]
param(
    [int]$Port = 8080,
    [string]$BindHost = "0.0.0.0"
)

$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$webDir = Join-Path $root "web"

$lanIps = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
    Where-Object { $_.IPAddress -notlike "127.*" -and $_.IPAddress -notlike "169.254.*" } |
    Select-Object -ExpandProperty IPAddress -Unique

Write-Host "=== OpenGrimdark-XR — Serveur Web Mobile / LAN / WAN ===" -ForegroundColor Cyan
Write-Host "PC local   : http://localhost:$Port/web/play2d.html" -ForegroundColor Green
foreach ($ip in $lanIps) {
    Write-Host "Mobile LAN : http://${ip}:$Port/                  (redirige vers 2D mobile)" -ForegroundColor Yellow
    Write-Host "Jeu 2D     : http://${ip}:$Port/web/play2d.html   (2D mobile adaptatif)" -ForegroundColor Yellow
    Write-Host "Table 3D   : http://${ip}:$Port/web/index.html    (3D hors ligne)" -ForegroundColor DarkYellow
    Write-Host "Quest 3S   : http://${ip}:$Port/web/xr.html       (WebXR nécessite HTTPS en WAN)" -ForegroundColor DarkGray
}
Write-Host "`nAccès WAN sécurisé (optionnel, zéro port ouvert sur la box) :" -ForegroundColor Cyan
Write-Host "  cloudflared tunnel --url http://localhost:$Port"
Write-Host "  (ou Tailscale / VPN personnel)"
Write-Host "`nDémarrage du serveur HTTP sur ${BindHost}:$Port (Ctrl+C pour arrêter)..." -ForegroundColor Green

& python -m http.server $Port --bind $BindHost --directory $root
