@echo off
:: UKUns Downloader Uninstaller
:: Works standalone OR called by Windows Add/Remove Programs

:: Ask for confirmation unless called silently
if "%1"=="--silent" goto :do_uninstall

echo.
echo  UKUns Downloader - Uninstaller
echo  ================================
echo.
echo  This will remove:
echo    - App files from %USERPROFILE%\UKUns_Downloader
echo    - Desktop shortcut
echo    - Start Menu shortcut
echo    - Windows registry entry
echo.
echo  yt-dlp and Python will NOT be removed.
echo.
choice /m "  Proceed with uninstall?"
if %errorlevel% NEQ 1 (
    echo  Uninstall cancelled.
    pause
    exit /b 0
)

:do_uninstall
set INSTALL_DIR=%USERPROFILE%\UKUns_Downloader
set DESK_SC=%USERPROFILE%\Desktop\UKUns Downloader.lnk
set START_SC=%APPDATA%\Microsoft\Windows\Start Menu\Programs\UKUns Downloader.lnk

echo  Removing shortcuts...
if exist "%DESK_SC%"  del /F /Q "%DESK_SC%"
if exist "%START_SC%" del /F /Q "%START_SC%"

echo  Removing registry entry...
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\UKUnsDownloader" /f >nul 2>&1

echo  Removing app files...
:: Can't delete ourselves while running from INSTALL_DIR
:: Copy this bat to temp and re-run from there if needed
if /i "%~dp0"=="%INSTALL_DIR%\" (
    :: Running from install dir — copy to temp and relaunch
    copy /Y "%~f0" "%TEMP%\ukuns_uninstall_temp.bat" >nul
    start "" /wait cmd /c "%TEMP%\ukuns_uninstall_temp.bat" --from-temp "%INSTALL_DIR%"
    del /F /Q "%TEMP%\ukuns_uninstall_temp.bat" >nul 2>&1
    exit /b 0
)

:: Called with --from-temp, INSTALL_DIR passed as arg
if "%2" NEQ "" set INSTALL_DIR=%2

:: Wait a moment for original process to exit
timeout /t 1 /nobreak >nul

if exist "%INSTALL_DIR%" (
    rmdir /S /Q "%INSTALL_DIR%"
    if exist "%INSTALL_DIR%" (
        echo  [WARN] Some files could not be deleted. Please delete manually:
        echo         %INSTALL_DIR%
    ) else (
        echo  App files removed.
    )
)

if "%1"=="--silent" exit /b 0

echo.
echo  Uninstall complete!
echo.
pause
