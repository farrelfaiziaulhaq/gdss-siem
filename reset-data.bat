@echo off
title Ruang Keputusan SIEM - Reset Data Awal (0/3 Menilai)
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" -Reset %*
if errorlevel 1 (
  echo.
  pause
)
