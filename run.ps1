#Requires -Version 5.1
<#
.SYNOPSIS
  Runner 1 perintah untuk GDSS SIEM di Windows (Auto-Sync Firebase Emulator / Mirror Lokal Terpadu + Server Web).
.EXAMPLE
  .\run.ps1             # Langsung jalan instan & siap demo (auto-seed bila pertama kali)
  .\run.ps1 -Contoh     # Muat skenario 3/3 DM selesai menilai (siap CISO klik Voting Borda)
  .\run.ps1 -Konsensus  # Muat skenario lengkap sampai konsensus selesai (Wazuh terpilih)
  .\run.ps1 -Reset      # Reset ke 0/3 DM menilai (demo pengisian dari nol)
  .\run.ps1 -Offline    # Jalan instan <1 detik tanpa Java / Firebase CLI (Mirror Lokal Terpadu)
  .\run.ps1 -Eval       # Cetak tabel audit perhitungan ROC + SAW + Borda di terminal
  .\run.ps1 -Release    # Paksa build/jalankan binary release
  .\run.ps1 -Dev        # Mode pengembangan (cargo leptos serve + hot-reload)
  .\run.ps1 -NoBrowser  # Jalankan tanpa membuka tab browser otomatis
#>
param(
    [switch]$Reset,
    [switch]$Contoh,
    [switch]$Konsensus,
    [switch]$Offline,
    [switch]$NoEmulator,
    [switch]$Eval,
    [switch]$Release,
    [switch]$Dev,
    [switch]$NoBrowser
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Write-Ok($msg)   { Write-Host "[OK] $msg" -ForegroundColor Green }
function Write-Info($msg) { Write-Host "[..] $msg" -ForegroundColor Yellow }
function Write-Warn($msg) { Write-Host "[!!] $msg" -ForegroundColor Magenta }
function Stop-Fail($msg)  { Write-Host "[X]  $msg" -ForegroundColor Red; exit 1 }

$cargo  = Join-Path $env:USERPROFILE ".cargo\bin"
$npmBin = Join-Path $env:APPDATA "npm"
$env:Path = "$cargo;$npmBin;$env:Path"
if (-not $env:JAVA_TOOL_OPTIONS) {
    $env:JAVA_TOOL_OPTIONS = "-Xms16m -Xmx160m -XX:+UseSerialGC -XX:TieredStopAtLevel=1 -XX:CICompilerCount=1 -XX:ReservedCodeCacheSize=32m -XX:CompressedClassSpaceSize=32m -XX:MaxMetaspaceSize=96m -Xss512k"
}
if (-not $env:CARGO_BUILD_JOBS)  { $env:CARGO_BUILD_JOBS = "2" }

function Get-JavaMajor([string]$JavaExe) {
    try {
        $jdkHome = Split-Path -Parent (Split-Path -Parent $JavaExe)
        $relFile = Join-Path $jdkHome "release"
        if (Test-Path $relFile) {
            $txt = Get-Content $relFile -Raw -ErrorAction SilentlyContinue
            if ($txt -match 'JAVA_VERSION="(\d+)') {
                return [int]$Matches[1]
            }
        }
    } catch {}
    try {
        $psi = New-Object System.Diagnostics.ProcessStartInfo
        $psi.FileName = $JavaExe
        $psi.Arguments = "-version"
        $psi.RedirectStandardError = $true
        $psi.RedirectStandardOutput = $true
        $psi.UseShellExecute = $false
        $psi.CreateNoWindow = $true
        $proc = [System.Diagnostics.Process]::Start($psi)
        $out = $proc.StandardError.ReadToEnd() + "`n" + $proc.StandardOutput.ReadToEnd()
        $proc.WaitForExit()
        if ($out -match 'version "(\d+)') {
            return [int]$Matches[1]
        }
    } catch {}
    return 0
}

function Ensure-Java21 {
    $current = Get-Command java -ErrorAction SilentlyContinue
    if ($current -and (Get-JavaMajor $current.Source) -ge 21) {
        return $true
    }
    $roots = @(
        "C:\Program Files\Eclipse Adoptium",
        "C:\Program Files\Java",
        "C:\Program Files\Microsoft",
        "C:\Program Files\Zulu",
        "C:\Program Files\Amazon Corretto",
        (Join-Path $env:LOCALAPPDATA "Programs")
    )
    $bestExe = $null
    $bestVer = 0
    foreach ($root in $roots) {
        if (-not (Test-Path $root)) { continue }
        Get-ChildItem -Path $root -Directory -ErrorAction SilentlyContinue | ForEach-Object {
            $exe = Join-Path $_.FullName "bin\java.exe"
            if (Test-Path $exe) {
                $v = Get-JavaMajor $exe
                if ($v -ge 21 -and $v -gt $bestVer) {
                    $bestVer = $v
                    $bestExe = $exe
                }
            }
        }
    }
    if ($bestExe) {
        $binDir = Split-Path -Parent $bestExe
        $homeDir = Split-Path -Parent $binDir
        $env:JAVA_HOME = $homeDir
        $env:Path = "$binDir;$env:Path"
        Write-Ok "Menggunakan Java $bestVer ($homeDir)"
        return $true
    }
    return $false
}

function Test-TcpPort([string]$HostName, [int]$Port) {
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $iar = $client.BeginConnect($HostName, $Port, $null, $null)
        if (-not $iar.AsyncWaitHandle.WaitOne(500, $false)) { return $false }
        $client.EndConnect($iar)
        return $true
    } catch {
        return $false
    } finally {
        $client.Close()
    }
}

# Cek biner release lokal (di root paket rilis ataupun di target\release)
$rootExe    = Join-Path $PSScriptRoot "gdss-siem.exe"
$targetExe  = Join-Path $PSScriptRoot "target\release\gdss-siem.exe"
$hasRootBundle   = (Test-Path $rootExe) -and (Test-Path (Join-Path $PSScriptRoot "site\pkg"))
$hasTargetBundle = (Test-Path $targetExe) -and (Test-Path (Join-Path $PSScriptRoot "target\site\pkg"))
$hasPrebuilt     = $hasRootBundle -or $hasTargetBundle
$useRelease      = (-not $Dev) -and ($Release -or $hasPrebuilt)

if ($Eval) {
    if ($hasRootBundle)   { & $rootExe --eval; exit $LASTEXITCODE }
    if ($hasTargetBundle) { & $targetExe --eval; exit $LASTEXITCODE }
    & cargo run --features ssr -- --eval
    exit $LASTEXITCODE
}

$useOffline = $Offline -or $NoEmulator

if (-not $useRelease -and -not (Get-Command cargo-leptos -ErrorAction SilentlyContinue)) {
    Write-Info "cargo-leptos belum tersedia, menjalankan setup.ps1..."
    & powershell -NoProfile -ExecutionPolicy Bypass -File "$PSScriptRoot\setup.ps1"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

if (-not $env:FIREBASE_PROJECT_ID) { $env:FIREBASE_PROJECT_ID = "demo-gdss-siem" }
if (-not $env:FIREBASE_API_KEY)    { $env:FIREBASE_API_KEY = "demo-key" }
if (-not $env:LEPTOS_SITE_ADDR)    { $env:LEPTOS_SITE_ADDR = "127.0.0.1:3000" }

if ($Konsensus)    { $env:GDSS_INIT_SCENARIO = "konsensus" }
elseif ($Contoh)   { $env:GDSS_INIT_SCENARIO = "siap_voting" }
elseif ($Reset)    { $env:GDSS_INIT_SCENARIO = "kosong" }

$emuProc = $null
$emuActive = $false

try {
    if (-not $useOffline) {
        $hasJava21 = Ensure-Java21
        $hasFirebaseCli = [bool](Get-Command firebase -ErrorAction SilentlyContinue)

        if (-not $hasJava21 -or -not $hasFirebaseCli) {
            Write-Info "Mencoba melengkapi runtime Firebase Emulator (Java 21 & Firebase CLI)..."
            try {
                & powershell -NoProfile -ExecutionPolicy Bypass -File "$PSScriptRoot\setup.ps1" -Runtime
            } catch {}
            $hasJava21 = Ensure-Java21
            $hasFirebaseCli = [bool](Get-Command firebase -ErrorAction SilentlyContinue)
        }

        if ($hasJava21 -and $hasFirebaseCli) {
            if (-not $env:FIREBASE_AUTH_EMULATOR_HOST) { $env:FIREBASE_AUTH_EMULATOR_HOST = "127.0.0.1:9099" }
            if (-not $env:FIRESTORE_EMULATOR_HOST)     { $env:FIRESTORE_EMULATOR_HOST = "127.0.0.1:8088" }

            $storeParts = $env:FIRESTORE_EMULATOR_HOST -split ":"
            $storeHost  = $storeParts[0]; $storePort = [int]$storeParts[1]
            $authParts  = $env:FIREBASE_AUTH_EMULATOR_HOST -split ":"
            $authHost   = $authParts[0];  $authPort  = [int]$authParts[1]

            if ((Test-TcpPort $storeHost $storePort) -and (Test-TcpPort $authHost $authPort)) {
                Write-Ok "Firebase Emulator sudah aktif di $($env:FIRESTORE_EMULATOR_HOST) & $($env:FIREBASE_AUTH_EMULATOR_HOST)"
                $emuActive = $true
            } else {
                Write-Info "Menyalakan Firebase Emulator (Auth :$authPort, Firestore :$storePort, UI :4000)..."
                $emuProc = Start-Process -FilePath "cmd.exe" `
                    -ArgumentList "/c firebase emulators:start --project $($env:FIREBASE_PROJECT_ID) > .firebase-emulator.log 2>&1" `
                    -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -PassThru
                for ($i = 0; $i -lt 90; $i++) {
                    if ($emuProc.HasExited) { break }
                    if ((Test-TcpPort $storeHost $storePort) -and (Test-TcpPort $authHost $authPort)) {
                        $emuActive = $true
                        break
                    }
                    Start-Sleep -Seconds 1
                }
                if ($emuActive) {
                    Write-Ok "Firebase Emulator siap (sinkronisasi data ditangani otomatis oleh server Rust)"
                } else {
                    Write-Warn "Firebase Emulator tidak dapat dinyalakan saat ini — beralih otomatis ke Firestore Mirror Lokal Terpadu!"
                    $useOffline = $true
                }
            }
        } else {
            Write-Warn "Java >= 21 atau Firebase CLI belum tersedia — menjalankan otomatis dalam mode Firestore Mirror Lokal Terpadu!"
            $useOffline = $true
        }
    }

    if ($useOffline) {
        $env:GDSS_OFFLINE = "1"
        Remove-Item Env:FIREBASE_AUTH_EMULATOR_HOST -ErrorAction SilentlyContinue
        Remove-Item Env:FIRESTORE_EMULATOR_HOST -ErrorAction SilentlyContinue
        Write-Ok "Mode Firestore Mirror Lokal Terpadu aktif (tanpa ketergantungan eksternal)"
    }

    Write-Host ""
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host "  Aplikasi Web GDSS : http://$($env:LEPTOS_SITE_ADDR)" -ForegroundColor Green
    if ($emuActive) {
        Write-Host "  Firebase UI Live  : http://127.0.0.1:4000" -ForegroundColor Green
    } else {
        Write-Host "  Mesin Database    : Firestore Mirror Lokal Terpadu (data/)" -ForegroundColor Yellow
    }
    Write-Host "  Akun Demo (1-Klik tersedia langsung di halaman Login):"
    Write-Host "    - CISO (Lvl 3)  : ciso@gdss-siem.test     / ciso-gdss-2026"
    Write-Host "    - SOC  (Lvl 2)  : soc@gdss-siem.test      / soc-gdss-2026"
    Write-Host "    - Net  (Lvl 1)  : netadmin@gdss-siem.test / netadmin-gdss-2026"
    Write-Host "  Tekan Ctrl+C untuk menghentikan server."
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host ""

    $appArgs = @()
    if ($Konsensus)  { $appArgs += "--konsensus" }
    elseif ($Contoh) { $appArgs += "--contoh" }
    elseif ($Reset)  { $appArgs += "--reset" }
    if ($useOffline) { $appArgs += "--offline" }

    if ($useRelease) {
        if (-not $hasPrebuilt) {
            Write-Info "Membangun versi release..."
            & cargo leptos build --release
            if ($LASTEXITCODE -ne 0) { Stop-Fail "Build release gagal." }
            $hasTargetBundle = $true
        }
        $env:LEPTOS_ENV = "PROD"
        $env:LEPTOS_SITE_PKG_DIR = "pkg"
        if ($hasRootBundle) {
            $env:LEPTOS_SITE_ROOT = "site"
            $exeToRun = $rootExe
        } else {
            $env:LEPTOS_SITE_ROOT = "target/site"
            $exeToRun = $targetExe
        }

        if (-not $NoBrowser) {
            Start-Job -ScriptBlock {
                param($addr)
                $p = ($addr -split ":")[1]
                for ($i = 0; $i -lt 30; $i++) {
                    Start-Sleep -Milliseconds 400
                    try {
                        $c = New-Object System.Net.Sockets.TcpClient("127.0.0.1", [int]$p)
                        $c.Close()
                        Start-Process "http://$addr"
                        break
                    } catch {}
                }
            } -ArgumentList $env:LEPTOS_SITE_ADDR | Out-Null
        }
        & $exeToRun @appArgs
    } else {
        & cargo leptos serve
    }
} finally {
    if ($emuProc -and -not $emuProc.HasExited) {
        Write-Host ""
        Write-Info "Menghentikan Firebase Emulator..."
        & cmd.exe /c "taskkill /PID $($emuProc.Id) /T /F >nul 2>&1"
    }
}
