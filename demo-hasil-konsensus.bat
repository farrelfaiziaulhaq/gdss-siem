@echo off
title Ruang Keputusan SIEM - Demo Hasil Konsensus Lengkap (Wazuh Terpilih)
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" -Konsensus %*
if errorlevel 1 (
  echo.
  pause
)
