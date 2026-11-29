@echo off
chcp 65001 >nul
title Wesnoth Fighters Studio v2.0 — Suite de Certification
set "ROOT=%~dp0"
python "%ROOT%studio\tests\verify_studio_v2.py"
echo.
pause
