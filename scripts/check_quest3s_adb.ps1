<#
.SYNOPSIS
    Vérifie si un casque Meta Quest 3S est connecté via ADB (C:\Android\platform-tools\adb.exe).
#>
$adb = "C:\Android\platform-tools\adb.exe"
if (-not (Test-Path $adb)) {
    $cmd = Get-Command adb -ErrorAction SilentlyContinue
    if ($cmd) { $adb = $cmd.Source } else { Write-Error "adb introuvable."; exit 1 }
}

Write-Host "=== Appareils Android / Meta Quest détectés ===" -ForegroundColor Cyan
& $adb devices -l
Write-Host "`nPour installer un APK généré par Godot :" -ForegroundColor Yellow
Write-Host "  `"$adb`" install -r build\OpenGrimdarkXR-Quest3S.apk"
