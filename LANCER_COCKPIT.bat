@echo off
chcp 65001 >nul
title Wesnoth Fighters Studio v2.0 — Cockpit Visuel Live (Port 8090)
set "ROOT=%~dp0"
echo ====================================================================
echo   WESNOTH FIGHTERS STUDIO v2.0 — COCKPIT VISUEL INTERACTIF
echo   URL : http://127.0.0.1:8090/
echo ====================================================================
start "" "http://127.0.0.1:8090/"
python "%ROOT%studio\scripts\cockpit_server.py"
pause
