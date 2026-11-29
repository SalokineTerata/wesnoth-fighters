@echo off
setlocal EnableDelayedExpansion
title Wesnoth Fighters Studio v2.0 - Sentinelle Quota 100%% Gemini (check_quota.bat - 90s)

set "STUDIO_ROOT=%~dp0"
set "SENTINEL_SCRIPT=%STUDIO_ROOT%studio\scripts\quota_sentinel.py"
set "INTERVAL_SEC=90"

if /I "%~1"=="--once" (
    python "%SENTINEL_SCRIPT%" check
    exit /b !ERRORLEVEL!
)

if /I "%~1"=="--simulate" (
    python "%SENTINEL_SCRIPT%" simulate
    exit /b !ERRORLEVEL!
)

if /I "%~1"=="--status" (
    python "%SENTINEL_SCRIPT%" status
    exit /b !ERRORLEVEL!
)

if /I "%~1"=="--pause" (
    python "%SENTINEL_SCRIPT%" pause --reason "%~2"
    exit /b !ERRORLEVEL!
)

if /I "%~1"=="--resume" (
    python "%SENTINEL_SCRIPT%" resume
    exit /b !ERRORLEVEL!
)

echo ========================================================================================
echo   WESNOTH FIGHTERS STUDIO v2.0 - SENTINELLE QUOTA 100%% GEMINI (CYCLE %INTERVAL_SEC%s)
echo   Gouvernance : Modeles Gemini exclusifs (7 Pro / 19 Flash - Invariant 8)
echo   Erreur / Quota 0%% : Mise en pause deterministe (studio_paused.lock + Cockpit)
echo   Retour Quota      : Relance automatique du studio en mode 100%% Gemini
echo ========================================================================================

:daemon_loop
python "%SENTINEL_SCRIPT%" check
rem Attente compatible console ET arriere-plan (timeout.exe echoue si stdin est redirige)
set /a PING_COUNT=%INTERVAL_SEC%+1
ping -n %PING_COUNT% 127.0.0.1 >nul 2>&1
goto :daemon_loop
