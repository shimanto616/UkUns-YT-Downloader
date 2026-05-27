@echo off
setlocal enabledelayedexpansion
title UKUns Downloader - Installer
color 5F

echo.
echo  ============================================================
echo     UKUns Downloader - Installer
echo  ============================================================
echo.

if "%1"=="--relaunched" goto :main
cmd /k "%~f0" --relaunched
exit

:main

net session >nul 2>&1
if %errorlevel% NEQ 0 (
    echo  [WARN] Not running as Administrator.
    echo         Right-click install.bat - Run as administrator for best results.
    echo.
)

:: ── Check Python ─────────────────────────────────────────────────────────────
echo  [1/4] Checking Python...
where python >nul 2>&1
if %errorlevel% NEQ 0 (
    echo  Python not found. Downloading Python 3.11...
    set PY_URL=https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe
    set PY_EXE=%TEMP%\python_installer.exe
    powershell -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri '%PY_URL%' -OutFile '%PY_EXE%'"
    if not exist "%PY_EXE%" (
        echo  [ERROR] Could not download Python. Install from https://www.python.org
        pause
        exit /b 1
    )
    echo  Installing Python...
    "%PY_EXE%" /quiet InstallAllUsers=0 PrependPath=1 Include_pip=1
    del "%PY_EXE%" >nul 2>&1
    for /f "skip=2 tokens=3*" %%A in ('reg query "HKCU\Environment" /v PATH 2^>nul') do set "UPATH=%%A %%B"
    set "PATH=%PATH%;%UPATH%"
    where python >nul 2>&1
    if %errorlevel% NEQ 0 (
        echo  [ERROR] Python not found in PATH after install. Close and rerun as Administrator.
        pause
        exit /b 1
    )
    echo  Python installed OK.
) else (
    for /f "tokens=*" %%v in ('python --version 2^>^&1') do echo  Found: %%v
)

:: ── pip ───────────────────────────────────────────────────────────────────────
echo.
echo  [2/4] Upgrading pip...
python -m pip install --upgrade pip --quiet
echo  pip ready.

:: ── yt-dlp ───────────────────────────────────────────────────────────────────
echo.
echo  [3/4] Installing yt-dlp...
python -m pip install yt-dlp --upgrade --quiet
if %errorlevel% NEQ 0 (
    echo  [ERROR] Failed to install yt-dlp.
    pause
    exit /b 1
)
echo  yt-dlp installed OK.

:: ── ffmpeg ───────────────────────────────────────────────────────────────────
echo.
echo  [3b] Checking ffmpeg...
where ffmpeg >nul 2>&1
if %errorlevel% NEQ 0 (
    echo  ffmpeg not found. Trying winget...
    winget install --id Gyan.FFmpeg -e --silent >nul 2>&1
    where ffmpeg >nul 2>&1
    if %errorlevel% NEQ 0 (
        echo  Downloading ffmpeg manually...
        set FFZIP=%TEMP%\ffmpeg.zip
        set FFDIR=%USERPROFILE%\ffmpeg
        powershell -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri 'https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip' -OutFile '!FFZIP!'"
        if exist "!FFZIP!" (
            powershell -Command "Expand-Archive -Path '!FFZIP!' -DestinationPath '!FFDIR!' -Force"
            del "!FFZIP!" >nul 2>&1
            for /f "delims=" %%d in ('dir /b /ad "!FFDIR!\ffmpeg*" 2^>nul') do set "FFBIN=!FFDIR!\%%d\bin"
            if defined FFBIN (
                powershell -Command "[Environment]::SetEnvironmentVariable('PATH', [Environment]::GetEnvironmentVariable('PATH','User') + ';!FFBIN!', 'User')"
                set "PATH=%PATH%;!FFBIN!"
                echo  ffmpeg installed to !FFBIN!
            )
        ) else (
            echo  [WARN] Could not auto-install ffmpeg. Video merging may not work.
        )
    ) else (
        echo  ffmpeg installed via winget.
    )
) else (
    echo  ffmpeg already installed.
)

:: ── Copy app files ────────────────────────────────────────────────────────────
echo.
echo  [4/4] Installing UKUns Downloader...
set INSTALL_DIR=%USERPROFILE%\UKUns_Downloader
if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"

set SCRIPT_DIR=%~dp0
if not exist "%SCRIPT_DIR%UKUns_Downloader.py" (
    echo  [ERROR] UKUns_Downloader.py not found next to install.bat
    pause
    exit /b 1
)
copy /Y "%SCRIPT_DIR%UKUns_Downloader.py" "%INSTALL_DIR%\UKUns_Downloader.py" >nul
if exist "%SCRIPT_DIR%icon.ico" copy /Y "%SCRIPT_DIR%icon.ico" "%INSTALL_DIR%\icon.ico" >nul
echo  App copied to %INSTALL_DIR%

:: ── Launcher bat ─────────────────────────────────────────────────────────────
(
echo @echo off
echo start "" pythonw.exe "%INSTALL_DIR%\UKUns_Downloader.py"
) > "%INSTALL_DIR%\Launch UKUns Downloader.bat"

:: ── Desktop shortcut (with icon) ─────────────────────────────────────────────
set SHORTCUT=%USERPROFILE%\Desktop\UKUns Downloader.lnk
set ICON_FILE=%INSTALL_DIR%\icon.ico
powershell -Command ^
  "$ws=New-Object -ComObject WScript.Shell; $sc=$ws.CreateShortcut('%SHORTCUT%'); $sc.TargetPath='pythonw.exe'; $sc.Arguments='\"%INSTALL_DIR%\UKUns_Downloader.py\"'; $sc.WorkingDirectory='%INSTALL_DIR%'; $sc.IconLocation='%ICON_FILE%,0'; $sc.Description='UKUns Downloader'; $sc.Save()"
if exist "%SHORTCUT%" (echo  Desktop shortcut created.) else (echo  [WARN] Could not create desktop shortcut.)

:: ── Start Menu shortcut (with icon) ──────────────────────────────────────────
set STARTSC=%APPDATA%\Microsoft\Windows\Start Menu\Programs\UKUns Downloader.lnk
powershell -Command ^
  "$ws=New-Object -ComObject WScript.Shell; $sc=$ws.CreateShortcut('%STARTSC%'); $sc.TargetPath='pythonw.exe'; $sc.Arguments='\"%INSTALL_DIR%\UKUns_Downloader.py\"'; $sc.WorkingDirectory='%INSTALL_DIR%'; $sc.IconLocation='%ICON_FILE%,0'; $sc.Description='UKUns Downloader'; $sc.Save()"
echo  Start Menu shortcut created.

:: ── Rebuild icon cache so Windows picks up new icon immediately ──────────────
ie4uinit.exe -show >nul 2>&1

:: ── Uninstaller ───────────────────────────────────────────────────────────────
(
echo @echo off
echo echo Uninstalling UKUns Downloader...
echo rmdir /S /Q "%INSTALL_DIR%"
echo del /F /Q "%SHORTCUT%" 2^>nul
echo del /F /Q "%STARTSC%" 2^>nul
echo echo Done. Press any key to close.
echo pause
) > "%INSTALL_DIR%\uninstall.bat"

:: ── Done — auto launch and close ─────────────────────────────────────────────
echo.
echo  ============================================================
echo     Installation Complete!
echo  ============================================================
echo.
echo   Installed to : %INSTALL_DIR%
echo   Desktop icon : UKUns Downloader
echo   To uninstall : %INSTALL_DIR%\uninstall.bat
echo.
echo  Launching app...
start "" pythonw.exe "%INSTALL_DIR%\UKUns_Downloader.py"
timeout /t 2 /nobreak >nul
exit
