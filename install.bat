@echo off
:: Thin launcher — silently starts the GUI installer (no cmd window stays open)
:: pythonw runs without a console window
where pythonw >nul 2>&1
if %errorlevel% EQU 0 (
    start "" pythonw.exe "%~dp0installer_gui.py"
) else (
    where python >nul 2>&1
    if %errorlevel% EQU 0 (
        start "" python.exe "%~dp0installer_gui.py"
    ) else (
        :: Python not found at all — download and run Python installer first, then retry
        powershell -WindowStyle Hidden -Command "& {[Net.ServicePointManager]::SecurityProtocol='Tls12'; Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe' -OutFile '$env:TEMP\pysetup.exe'}; Start-Process '$env:TEMP\pysetup.exe' '/quiet InstallAllUsers=0 PrependPath=1 Include_pip=1' -Wait; Start-Process python.exe '\""%~dp0installer_gui.py\"\"'"
    )
)
