<#
.SYNOPSIS
    Clone à la demande les 5 dépôts open source MIT forkés sous xaviercallens/ dans third_party/.
#>
$ErrorActionPreference = "Continue"
$dest = Join-Path $PSScriptRoot "..\third_party"
New-Item -ItemType Directory -Force -Path $dest | Out-Null

$forks = @(
    "xaviercallens/tabletop-club",
    "xaviercallens/godot-xr-tools",
    "xaviercallens/godot_openxr_vendors",
    "xaviercallens/Niemandsland",
    "xaviercallens/MR-Godot-Template"
)

foreach ($repo in $forks) {
    $name = $repo.Split("/")[1]
    $target = Join-Path $dest $name
    if (Test-Path $target) {
        Write-Host "Déjà cloné : $name" -ForegroundColor DarkGray
    } else {
        Write-Host "Clonage de $repo (shallow)..." -ForegroundColor Cyan
        & git clone --depth 1 "https://github.com/$repo.git" $target
    }
}
Write-Host "Terminé : voir docs/FORKS_ET_REUTILISATION.md" -ForegroundColor Green
