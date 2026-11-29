@echo off
chcp 65001 >nul
title Wesnoth Fighters Studio — Suite de Certification
set "ROOT=%~dp0"
python "%ROOT%studio\tests\verify_studio_v2.py"
echo.
pause
