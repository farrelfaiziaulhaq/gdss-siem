#Requires -Version 5.1
<#
.SYNOPSIS
  Mengemas hasil `cargo leptos build --release` di Windows menjadi bundel .zip mandiri
  yang bisa langsung dijalankan teman sekelompok dalam 1 klik tanpa perlu Rust / C++ Build Tools.
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\scripts\package_release.ps1 -Version v1.3.0
#>
param(
    [string]$Version = "v1.4.0"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$Name      = "gdss-siem-$Version-windows-x86_64"
$Stage     = Join-Path "dist" $Name
$Zip       = Join-Path "dist" "$Name.zip"
$Sha       = "$Zip.sha256"
$StableZip = Join-Path "dist" "gdss-siem-windows-x86_64.zip"
$StableSha = "$StableZip.sha256"

if (-not (Test-Path "target\release\gdss-siem.exe") -or -not (Test-Path "target\site\pkg")) {
    Write-Host "[..] Membangun target release Windows..." -ForegroundColor Yellow
    & cargo leptos build --release
    if ($LASTEXITCODE -ne 0) { throw "cargo leptos build --release gagal" }
}

New-Item -ItemType Directory -Force -Path "dist" | Out-Null
foreach ($item in @($Stage, $Zip, $Sha, $StableZip, $StableSha)) {
    if (Test-Path $item) { Remove-Item -Recurse -Force $item }
}

New-Item -ItemType Directory -Force -Path (Join-Path $Stage "scripts") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $Stage "data") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $Stage "docs") | Out-Null

Copy-Item "target\release\gdss-siem.exe" (Join-Path $Stage "gdss-siem.exe")
Copy-Item -Recurse "target\site" (Join-Path $Stage "site")
Copy-Item "data\gdss_seed.json" (Join-Path $Stage "data\gdss_seed.json")
Copy-Item "firebase.json", ".firebaserc", "firestore.rules", "README.md", "LICENSE", "run.ps1", "setup.ps1" $Stage
Copy-Item "scripts\seed_emulator.py" (Join-Path $Stage "scripts\seed_emulator.py")

$DocFiles = @(
    "docs\Laporan-Lengkap-GDSS-SIEM.pdf",
    "docs\Laporan-Lengkap-GDSS-SIEM.docx",
    "docs\Perhitungan-GDSS-SIEM.xlsx",
    "docs\Analisa-dan-Audit-E2E-GDSS-SIEM.vsdx",
    "docs\Presentasi-GDSS-SIEM-AI.pptx",
    "docs\Presentasi-GDSS-SIEM-AI.pdf",
    "docs\RANCANGAN.md",
    "docs\LAPORAN-DAN-TANYA-JAWAB.md",
    "docs\AUDIT-DAN-ANALISA-E2E.md"
)
foreach ($df in $DocFiles) {
    if (Test-Path $df) {
        Copy-Item $df (Join-Path $Stage "docs\")
    }
}
if (Test-Path "docs\visio-preview") {
    Copy-Item -Recurse "docs\visio-preview" (Join-Path $Stage "docs\visio-preview")
}

Set-Content -Path (Join-Path $Stage "start.bat") -Encoding ASCII -Value @"
@echo off
title Ruang Keputusan SIEM - GDSS (Siap Demo)
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" %*
if errorlevel 1 (
  echo.
  echo [INFO] Anda juga dapat menjalankan start-offline.bat untuk mode instan tanpa emulator.
  pause
)
"@

Set-Content -Path (Join-Path $Stage "demo-siap-voting.bat") -Encoding ASCII -Value @"
@echo off
title Ruang Keputusan SIEM - Demo Siap Voting CISO (3/3 Menilai)
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" -Contoh %*
if errorlevel 1 (
  echo.
  pause
)
"@

Set-Content -Path (Join-Path $Stage "demo-hasil-konsensus.bat") -Encoding ASCII -Value @"
@echo off
title Ruang Keputusan SIEM - Demo Hasil Konsensus Lengkap (Wazuh Terpilih)
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" -Konsensus %*
if errorlevel 1 (
  echo.
  pause
)
"@

Set-Content -Path (Join-Path $Stage "reset-data.bat") -Encoding ASCII -Value @"
@echo off
title Ruang Keputusan SIEM - Reset Data Awal (0/3 Menilai)
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" -Reset %*
if errorlevel 1 (
  echo.
  pause
)
"@

Set-Content -Path (Join-Path $Stage "start-offline.bat") -Encoding ASCII -Value @"
@echo off
title Ruang Keputusan SIEM - Mode Instan Tanpa Emulator
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" -Offline %*
if errorlevel 1 (
  echo.
  pause
)
"@

Set-Content -Path (Join-Path $Stage "cek-audit-perhitungan.bat") -Encoding ASCII -Value @"
@echo off
title Audit Matematis End-to-End GDSS SIEM (ROC + SAW + Borda)
cd /d "%~dp0"
"%~dp0gdss-siem.exe" --eval
echo.
pause
"@

Compress-Archive -Path $Stage -DestinationPath $Zip -Force
Copy-Item -Path $Zip -Destination $StableZip -Force

$hash = (Get-FileHash -Algorithm SHA256 $Zip).Hash.ToLower()
Set-Content -Path $Sha -Encoding ASCII -Value "$hash  $Name.zip"
Set-Content -Path $StableSha -Encoding ASCII -Value "$hash  gdss-siem-windows-x86_64.zip"

Write-Host "[OK] Paket rilis Windows siap: $Zip (+ alias stabil $StableZip)" -ForegroundColor Green
Get-Content $Sha
