@echo off
setlocal DisableDelayedExpansion
set "bin=%~dp0XEW\Binaries\Win32"
if not exist "%bin%\XComEW.exe" (
    echo Put Play.cmd in your copy of XCOM, next to the XEW folder.
    echo Then double-click Play.cmd there.
    pause
    exit /b 1
)
set "SteamAppId=200510"
set "SteamGameId=200510"
set "__COMPAT_LAYER=HIGHDPIAWARE"
start "" /d "%bin%" "%bin%\XComEW.exe" -FROMLAUNCHER -nohomedir
