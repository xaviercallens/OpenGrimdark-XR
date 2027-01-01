<#
.SYNOPSIS
    Installe localement (sur D:\, hors dépôt Git) les deux greffons MIT Godot 4.7.1 :
    - godot-xr-tools (depuis votre fork xaviercallens/godot-xr-tools)
    - godotopenxrvendors v5.2.1-stable (binaires officiels Meta Quest 3/3S Passthrough & Hand Tracking)
#>
[CmdletBinding()]
param(
    [string]$VendorsVersion = "5.2.1-stable"
)

$ErrorActionPreference = "Stop"
$proj   = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$addons = Join-Path $proj "godot_xr\addons"
$tp     = Join-Path $proj "third_party"
New-Item -ItemType Directory -Force -Path $addons, $tp | Out-Null

# 1. godot-xr-tools (via fork MIT)
$xrtRepo = Join-Path $tp "godot-xr-tools"
if (-not (Test-Path "$xrtRepo\addons\godot-xr-tools")) {
    Write-Host "Clonage shallow de xaviercallens/godot-xr-tools..." -ForegroundColor Cyan
    & git clone --depth 1 --single-branch "https://github.com/xaviercallens/godot-xr-tools.git" $xrtRepo
}
$xrtDst = Join-Path $addons "godot-xr-tools"
if (Test-Path $xrtDst) { Remove-Item $xrtDst -Recurse -Force }
Copy-Item -Path "$xrtRepo\addons\godot-xr-tools" -Destination $xrtDst -Recurse -Force
Write-Host "OK: godot-xr-tools installé dans $xrtDst" -ForegroundColor Green

# 2. godotopenxrvendors (release officielle précompilée)
$dlDir = Join-Path $tp "_downloads"
New-Item -ItemType Directory -Force -Path $dlDir | Out-Null
try {
    Write-Host "Téléchargement godotopenxrvendorsaddon.zip ($VendorsVersion)..." -ForegroundColor Cyan
    & gh release download $VendorsVersion --repo GodotVR/godot_openxr_vendors --pattern "godotopenxrvendorsaddon.zip" --dir $dlDir --clobber
    $extDir = Join-Path $dlDir "vendors_extract"
    if (Test-Path $extDir) { Remove-Item $extDir -Recurse -Force }
    Expand-Archive -Path (Join-Path $dlDir "godotopenxrvendorsaddon.zip") -DestinationPath $extDir -Force
    $found = Get-ChildItem $extDir -Directory -Recurse | Where-Object { $_.Name -eq "godotopenxrvendors" } | Select-Object -First 1
    if (-not $found) { throw "Dossier godotopenxrvendors introuvable dans l'archive." }
    $vDst = Join-Path $addons "godotopenxrvendors"
    if (Test-Path $vDst) { Remove-Item $vDst -Recurse -Force }
    Copy-Item -Path $found.FullName -Destination $vDst -Recurse -Force
    Write-Host "OK: godotopenxrvendors ($VendorsVersion) installé dans $vDst" -ForegroundColor Green
} finally {
    if (Test-Path $dlDir) { Remove-Item $dlDir -Recurse -Force }
}

Get-ChildItem $addons -Directory | ForEach-Object {
    $mb = [math]::Round(((Get-ChildItem $_.FullName -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum / 1MB), 1)
    Write-Host ("  - {0}: {1} MB" -f $_.Name, $mb)
}
