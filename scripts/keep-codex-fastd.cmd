@echo off
setlocal EnableExtensions

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0keep-codex-fastd.ps1" %*
exit /b %ERRORLEVEL%
