@echo off
rem Re:Zero Lost in Memories - the game for a phone on the same home network (serve.ps1 -Lan prints the address to open).
setlocal
cd /d "%~dp0"
title Re:Zero Lost in Memories - Telefon
if not exist "dist\index.html" (
  echo Missing dist\index.html. If developing from source, run "npm run build" in viewer\.
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0serve.ps1" -Port 5180 -Lan
if errorlevel 1 pause
