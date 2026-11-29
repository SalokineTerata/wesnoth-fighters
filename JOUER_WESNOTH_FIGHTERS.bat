@echo off
chcp 65001 >nul
title Wesnoth Fighters v1.1 - Vertical Slice 3D
echo ====================================================================
echo   WESNOTH FIGHTERS v1.1 - Vertical Slice 3D (Manette Xbox First)
echo ====================================================================
echo.

set "GAME_DIR=%~dp0game"
set "GODOT_EXE="

where godot.exe >nul 2>nul
if %errorlevel%==0 (
    for /f "delims=" %%I in ('where godot.exe') do (
        set "GODOT_EXE=%%I"
        goto :launch
    )
)

if exist "%LOCALAPPDATA%\Microsoft\WinGet\Links\godot.exe" (
    set "GODOT_EXE=%LOCALAPPDATA%\Microsoft\WinGet\Links\godot.exe"
    goto :launch
)

echo [ERREUR] Godot Engine 4.7.2 introuvable dans PATH ou WinGet.
echo Installez Godot 4.7.2 ou ajoutez godot.exe au PATH.
pause
exit /b 1

:launch
echo [OK] Lancement via : "%GODOT_EXE%"
echo [OK] Projet        : "%GAME_DIR%"
echo [OK] Controles     : Manette Xbox (X/Y/B/A/LB/RB/LT/RT) ou Clavier
echo.
start "" "%GODOT_EXE%" --path "%GAME_DIR%" --resolution 1920x1080
exit /b 0
