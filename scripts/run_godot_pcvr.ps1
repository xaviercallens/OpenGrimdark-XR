<#
.SYNOPSIS
    Lance OpenGrimdark-XR dans Godot 4.7.1 (PCVR RTX 2070 ou éditeur).
    Respecte le verrou GPU partagé RTX 2070 (`agora-gpu-plan.cmd status`).
#>
param(
    [switch]$Editor,
    [switch]$HeadlessCheck
)

$ErrorActionPreference = "Stop"
$godot = "D:\xdev\GODOT\Godot_v4.7.1-stable_win64_console.exe"
if (-not (Test-Path $godot)) {
    throw "Godot 4.7.1 introuvable : $godot"
}
$proj = Join-Path $PSScriptRoot "..\godot_xr"

if ($HeadlessCheck) {
    Write-Host "=== Validation headless Godot 4.7.1 (CPU uniquement, XR off) ===" -ForegroundColor Cyan
    & $godot --headless --xr-mode off --path $proj --quit-after 5
    exit $LASTEXITCODE
}

if (Get-Command "agora-gpu-plan.cmd" -ErrorAction SilentlyContinue) {
    $status = (& agora-gpu-plan.cmd status | Out-String) | ConvertFrom-Json
    if ($status.exclusive_active) {
        Write-Warning "RTX 2070 actuellement verrouillée par '$($status.lock.holder)' ($($status.lock.purpose))."
        Write-Warning "Attendez la libération avant de lancer un rendu PCVR lourd."
        exit 75
    }
}

if ($Editor) {
    & $godot -e --path $proj
} else {
    & $godot --path $proj
}
