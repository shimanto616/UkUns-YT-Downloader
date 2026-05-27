@echo off
:: Launcher for UKUns Downloader
:: Double-click this if the app doesn't open from shortcut

where pythonw >nul 2>&1
if %errorlevel% EQU 0 (
    start "" pythonw.exe "%~dp0UKUns_Downloader.py"
) else (
    where python >nul 2>&1
    if %errorlevel% EQU 0 (
        python "%~dp0UKUns_Downloader.py"
        pause
    ) else (
        echo Python not found. Run install.bat first.
        pause
    )
)
