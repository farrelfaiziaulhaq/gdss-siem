@echo off
title Ruang Keputusan SIEM - Mode Instan Tanpa Emulator
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" -Offline %*
if errorlevel 1 (
  echo.
  pause
)
