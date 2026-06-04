@echo off
setlocal EnableExtensions

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0codex-state-maintainerd.ps1" %*
exit /b %ERRORLEVEL%
