#Requires -Version 5.1
<#
.SYNOPSIS
  Setup otomatis seluruh dependensi GDSS SIEM di Windows (tanpa perlu Run as Administrator).
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\setup.ps1
  powershell -ExecutionPolicy Bypass -File .\setup.ps1 -Runtime
#>
param(
    [switch]$Runtime
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Write-Ok($msg)   { Write-Host "[OK] $msg" -ForegroundColor Green }
function Write-Info($msg) { Write-Host "[..] $msg" -ForegroundColor Yellow }
function Stop-Fail($msg)  { Write-Host "[X]  $msg" -ForegroundColor Red; exit 1 }

# Segarkan PATH dari Environment User + Machine agar instalasi baru langsung terbaca
function Refresh-Path {
    $machine = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $user    = [Environment]::GetEnvironmentVariable("Path", "User")
    $cargo   = Join-Path $env:USERPROFILE ".cargo\bin"
    $npmBin  = Join-Path $env:APPDATA "npm"
    $env:Path = "$cargo;$npmBin;$user;$machine"
}
Refresh-Path

function Find-Python {
    foreach ($candidate in @("python", "python3", "py")) {
        $cmd = Get-Command $candidate -ErrorAction SilentlyContinue
        if (-not $cmd) { continue }
        # Abaikan stub Microsoft Store WindowsApps yang tidak benar-benar terpasang
        if ($cmd.Source -like "*WindowsApps*" -and $candidate -ne "py") {
            try {
                $ver = & $candidate -c "import sys; print(sys.version_info[0])" 2>$null
                if ($LASTEXITCODE -ne 0 -or "$ver".Trim() -ne "3") { continue }
            } catch { continue }
        }
        try {
            if ($candidate -eq "py") {
                $ver = & py -3 -c "import sys; print(f'{sys.version_info[0]}.{sys.version_info[1]}')" 2>$null
                if ($LASTEXITCODE -eq 0 -and $ver) { return @("py", "-3", $ver.Trim()) }
            } else {
                $ver = & $candidate -c "import sys; print(f'{sys.version_info[0]}.{sys.version_info[1]}')" 2>$null
                if ($LASTEXITCODE -eq 0 -and $ver -like "3.*") { return @($candidate, "", $ver.Trim()) }
            }
        } catch { continue }
    }
    return $null
}

# 1. Python 3
$py = Find-Python
if (-not $py -and (Get-Command winget -ErrorAction SilentlyContinue)) {
    Write-Info "Python 3 belum ditemukan, memasang via winget..."
    winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
    Refresh-Path
    $py = Find-Python
}
if (-not $py) {
    Stop-Fail "Python 3 belum terpasang. Unduh dari https://www.python.org/downloads/ (centang 'Add python.exe to PATH')."
}
Write-Ok "Python $($py[2]) tersedia ($($py[0]))"

# 2. Java >= 21 (wajib untuk Cloud Firestore Emulator pada Firebase CLI v15+)
if (-not $env:JAVA_TOOL_OPTIONS) {
    $env:JAVA_TOOL_OPTIONS = "-Xms16m -Xmx160m -XX:+UseSerialGC -XX:TieredStopAtLevel=1 -XX:CICompilerCount=1 -XX:ReservedCodeCacheSize=32m -XX:CompressedClassSpaceSize=32m -XX:MaxMetaspaceSize=96m -Xss512k"
}
function Get-JavaMajor([string]$JavaExe) {
    try {
        $jdkHome = Split-Path -Parent (Split-Path -Parent $JavaExe)
        $relFile = Join-Path $jdkHome "release"
        if (Test-Path $relFile) {
            $txt = Get-Content $relFile -Raw -ErrorAction SilentlyContinue
            if ($txt -match 'JAVA_VERSION="(\d+)') { return [int]$Matches[1] }
        }
    } catch {}
    try {
        $psi = New-Object System.Diagnostics.ProcessStartInfo
        $psi.FileName = $JavaExe; $psi.Arguments = "-version"
        $psi.RedirectStandardError = $true; $psi.RedirectStandardOutput = $true
        $psi.UseShellExecute = $false; $psi.CreateNoWindow = $true
        $proc = [System.Diagnostics.Process]::Start($psi)
        $out = $proc.StandardError.ReadToEnd() + "`n" + $proc.StandardOutput.ReadToEnd()
        $proc.WaitForExit()
        if ($out -match 'version "(\d+)') { return [int]$Matches[1] }
    } catch {}
    return 0
}
function Find-Java21 {
    $cur = Get-Command java -ErrorAction SilentlyContinue
    if ($cur -and (Get-JavaMajor $cur.Source) -ge 21) { return $cur.Source }
    foreach ($root in @("C:\Program Files\Eclipse Adoptium","C:\Program Files\Java","C:\Program Files\Microsoft","C:\Program Files\Zulu","C:\Program Files\Amazon Corretto",(Join-Path $env:LOCALAPPDATA "Programs"))) {
        if (-not (Test-Path $root)) { continue }
        foreach ($d in (Get-ChildItem -Path $root -Directory -ErrorAction SilentlyContinue)) {
            $exe = Join-Path $d.FullName "bin\java.exe"
            if ((Test-Path $exe) -and (Get-JavaMajor $exe) -ge 21) { return $exe }
        }
    }
    return $null
}
$java21 = Find-Java21
if (-not $java21 -and (Get-Command winget -ErrorAction SilentlyContinue)) {
    Write-Info "Java >= 21 belum ditemukan, memasang Eclipse Temurin JRE 21 via winget..."
    winget install -e --id EclipseAdoptium.Temurin.21.JRE --accept-package-agreements --accept-source-agreements
    Refresh-Path
    $java21 = Find-Java21
}
if (-not $java21) {
    Stop-Fail "Java (JRE/JDK >= 21) belum terpasang. Unduh dari https://adoptium.net/"
}
Write-Ok "Java >= 21 tersedia ($java21)"

# 3. Node.js & npm (wajib untuk Firebase CLI)
if (-not (Get-Command node -ErrorAction SilentlyContinue) -or -not (Get-Command npm -ErrorAction SilentlyContinue)) {
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        Write-Info "Node.js belum ditemukan, memasang Node.js LTS via winget..."
        winget install -e --id OpenJS.NodeJS.LTS --accept-package-agreements --accept-source-agreements
        Refresh-Path
    }
}
if (-not (Get-Command node -ErrorAction SilentlyContinue) -or -not (Get-Command npm -ErrorAction SilentlyContinue)) {
    Stop-Fail "Node.js & npm belum terpasang. Unduh LTS dari https://nodejs.org/"
}
Write-Ok "Node.js $(& node --version) tersedia"

# 4. Firebase CLI
if (-not (Get-Command firebase -ErrorAction SilentlyContinue)) {
    Write-Info "Memasang Firebase CLI via npm..."
    & cmd.exe /c "npm install -g firebase-tools"
    if ($LASTEXITCODE -ne 0) { Stop-Fail "Gagal memasang firebase-tools." }
    Refresh-Path
}
Write-Ok "Firebase CLI tersedia"

if ($Runtime) {
    Write-Host ""
    Write-Ok "Dependensi runtime Windows siap!"
    exit 0
}

# 5. Rust (untuk kompilasi dari source code)
if (-not (Get-Command rustc -ErrorAction SilentlyContinue) -or -not (Get-Command cargo -ErrorAction SilentlyContinue)) {
    Write-Info "Memasang Rust (rustup)..."
    $rustup = Join-Path $env:TEMP "rustup-init.exe"
    Invoke-WebRequest -Uri "https://win.rustup.rs/x86_64" -OutFile $rustup -UseBasicParsing
    & $rustup -y --profile minimal
    if ($LASTEXITCODE -ne 0) {
        Stop-Fail "Gagal memasang Rust. Jika terkendala C++ Build Tools, gunakan paket Release Windows (.zip) agar tidak perlu kompilasi!"
    }
    Refresh-Path
}
Write-Ok "Rust $(& rustc --version) tersedia"

# 6. Target WASM
$targets = & rustup target list --installed
if ($targets -notcontains "wasm32-unknown-unknown") {
    Write-Info "Menambahkan target wasm32-unknown-unknown..."
    & rustup target add wasm32-unknown-unknown
}
Write-Ok "Target wasm32-unknown-unknown tersedia"

# 7. cargo-leptos (via cargo-binstall agar tidak perlu kompilasi lama)
if (-not (Get-Command cargo-leptos -ErrorAction SilentlyContinue)) {
    Write-Info "Memasang cargo-leptos..."
    if (-not (Get-Command cargo-binstall -ErrorAction SilentlyContinue)) {
        $zip = Join-Path $env:TEMP "cargo-binstall.zip"
        $dir = Join-Path $env:USERPROFILE ".cargo\bin"
        New-Item -ItemType Directory -Force -Path $dir | Out-Null
        Invoke-WebRequest -Uri "https://github.com/cargo-bins/cargo-binstall/releases/latest/download/cargo-binstall-x86_64-pc-windows-msvc.zip" -OutFile $zip -UseBasicParsing
        Expand-Archive -Path $zip -DestinationPath $dir -Force
    }
    & cargo binstall -y cargo-leptos
    if ($LASTEXITCODE -ne 0) {
        & cargo install cargo-leptos --locked
    }
    Refresh-Path
}
Write-Ok "cargo-leptos tersedia"

Write-Host ""
Write-Ok "Semua dependensi siap! Jalankan aplikasi dengan klik dua kali run.bat atau perintah: .\run.ps1"
