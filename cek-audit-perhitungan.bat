@echo off
title Audit Matematis End-to-End GDSS SIEM (ROC + SAW + Borda)
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" -Eval
echo.
pause
