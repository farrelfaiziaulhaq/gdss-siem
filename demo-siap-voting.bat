@echo off
title Ruang Keputusan SIEM - Demo Siap Voting CISO (3/3 Menilai)
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" -Contoh %*
if errorlevel 1 (
  echo.
  pause
)
