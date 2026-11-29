@echo off
setlocal EnableDelayedExpansion
title Wesnoth Fighters Studio - Sentinelle Quota 100%% Gemini (check_quota.bat - 30s)

set "STUDIO_ROOT=%~dp0"
set "SENTINEL_SCRIPT=%STUDIO_ROOT%studio\scripts\quota_sentinel.py"
set "DAEMON_LOCK=%STUDIO_ROOT%studio\data\quota_daemon.lock"
set "INTERVAL_SEC=30"

if /I "%~1"=="--once" (
    python -X utf8 "%SENTINEL_SCRIPT%" check
    exit /b !ERRORLEVEL!
)

if /I "%~1"=="--simulate" (
    python -X utf8 "%SENTINEL_SCRIPT%" simulate
    exit /b !ERRORLEVEL!
)

if /I "%~1"=="--status" (
    python -X utf8 "%SENTINEL_SCRIPT%" status
    exit /b !ERRORLEVEL!
)

if /I "%~1"=="--pause" (
    python -X utf8 "%SENTINEL_SCRIPT%" pause --reason "%~2"
    exit /b !ERRORLEVEL!
)

if /I "%~1"=="--resume" (
    python -X utf8 "%SENTINEL_SCRIPT%" resume
    exit /b !ERRORLEVEL!
)

if not exist "%STUDIO_ROOT%studio\data" mkdir "%STUDIO_ROOT%studio\data"

rem Garde mono-instance propre via verrou descripteur Windows (libere automatiquement a l'arret)
call :try_daemon_lock 8>&2 2>nul
if errorlevel 1 (
    echo [CHECK_QUOTA] Une instance du daemon check_quota.bat est deja active ^(verrou quota_daemon.lock^). Arret doublon.
    exit /b 0
)
exit /b 0

:try_daemon_lock
call :start_daemon 9>"%DAEMON_LOCK%"
exit /b %ERRORLEVEL%

:start_daemon
echo ========================================================================================
echo   WESNOTH FIGHTERS STUDIO - SENTINELLE QUOTA 100%% GEMINI (CYCLE %INTERVAL_SEC%s)
echo   Gouvernance : Modeles Gemini 4 exclusifs (1 Carbon / 7 Neon / 20 Hydrogen - Inv. 8)
echo   Erreur / Quota 0%% : Mise en pause deterministe (studio_paused.lock + Cockpit)
echo   Retour Quota      : Relance automatique du studio en mode 100%% Gemini
echo ========================================================================================

:daemon_loop
python -X utf8 "%SENTINEL_SCRIPT%" check 2>&8
rem Attente compatible console ET arriere-plan (timeout.exe echoue si stdin est redirige)
set /a PING_COUNT=%INTERVAL_SEC%+1
ping -n %PING_COUNT% 127.0.0.1 >nul 2>&1
goto :daemon_loop
