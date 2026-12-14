@echo off
rem ==========================================================================
rem  Legal AI - Case Reasoning and Strategy Engine (Egyptian Commercial Law 17/1999)
rem  One-click launcher for Windows 10 and 11: extract the ZIP, then double-click RUN.bat.
rem
rem   1. find Python 3.10-3.14 (64-bit); offer to install Python 3.12 with winget if missing
rem   2. create (once) and activate the virtual environment
rem   3-7. scripts\launcher.py: packages (only when requirements.txt changed), Tesseract + Arabic,
rem        models (downloaded once), project files, then Streamlit in the browser
rem
rem  The virtual environment is kept in %USERPROFILE%\LegalAI\venv (short path, outside OneDrive,
rem  reused on every launch). Set LEGAL_AI_VENV to use another folder.
rem  This file is ASCII only on purpose; it works from folders with spaces and Arabic names.
rem ==========================================================================
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
title Legal AI - Case Reasoning and Strategy Engine
cd /d "%~dp0"
if errorlevel 1 goto :no_folder
set "PROJECT_DIR=%CD%"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"
if defined LEGAL_AI_VENV (set "VENV_DIR=%LEGAL_AI_VENV%") else (set "VENV_DIR=%USERPROFILE%\LegalAI\venv")
set "VENV_PY=%VENV_DIR%\Scripts\python.exe"

echo ==========================================================================
echo   Legal AI - Case Reasoning and Strategy Engine
echo   Egyptian Commercial Law No. 17 of 1999
echo ==========================================================================
echo   Project folder: "%PROJECT_DIR%"
echo.

rem ---- running from inside the ZIP (Windows opens it in a temporary folder) ----
echo "%PROJECT_DIR%" | findstr /i /c:"\AppData\Local\Temp\" >nul
if not errorlevel 1 goto :inside_zip
if not exist "%PROJECT_DIR%\scripts\launcher.py" goto :inside_zip

rem ---- 1/7 Python ----------------------------------------------------------
echo [1/7] Checking Python...
if exist "%VENV_PY%" (
    "%VENV_PY%" -c "import sys" >nul 2>&1
    if not errorlevel 1 goto :venv_ready
    echo       The saved virtual environment is damaged - it will be created again.
    rmdir /s /q "%VENV_DIR%" >nul 2>&1
)

set "PY_CMD="
for %%V in (3.12 3.11 3.13 3.14 3.10) do (
    if not defined PY_CMD (
        py -%%V -c "import sys; assert sys.maxsize > 2**32" >nul 2>&1
        if not errorlevel 1 set "PY_CMD=py -%%V"
    )
)
if not defined PY_CMD (
    python -c "import sys; assert (3, 10) <= sys.version_info[:2] <= (3, 14) and sys.maxsize > 2**32" >nul 2>&1
    if not errorlevel 1 set "PY_CMD=python"
)
if not defined PY_CMD call :install_python
if not defined PY_CMD goto :no_python
%PY_CMD% -c "import sys; print('      Python', sys.version.split()[0], 'found:', sys.executable)"

rem ---- 2/7 virtual environment ----------------------------------------------
echo [2/7] Creating the virtual environment (first run only)...
echo       "%VENV_DIR%"
%PY_CMD% -m venv "%VENV_DIR%"
if errorlevel 1 (
    echo [ERROR] Could not create the virtual environment in "%VENV_DIR%".
    echo         Check the free disk space and that the folder is writable, then run RUN.bat again.
    goto :fail
)
if not exist "%VENV_PY%" (
    echo [ERROR] The virtual environment was not created correctly.
    goto :fail
)
goto :activate

:venv_ready
echo       Using the existing virtual environment.
echo [2/7] Virtual environment: "%VENV_DIR%"

:activate
rem The virtual environment Python is called directly; activation is not required.

rem ---- 3/7 to 7/7 -------------------------------------------------------------
"%VENV_PY%" "%PROJECT_DIR%\scripts\launcher.py" %*
if errorlevel 1 goto :fail
echo.
echo The dashboard was stopped.
pause
endlocal
exit /b 0

rem ===========================================================================
:install_python
where winget >nul 2>&1
if errorlevel 1 exit /b 0
echo       Python 3.10-3.14 (64-bit) was not found.
choice /c YN /m "      Install Python 3.12 now with winget"
if errorlevel 2 exit /b 0
winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
    set PY_CMD="%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
)
exit /b 0

:no_python
echo.
python --version >nul 2>&1
if not errorlevel 1 (
    echo       Found on this computer:
    python -c "import sys, struct; print('       ', sys.version.split()[0], struct.calcsize('P') * 8, 'bit')"
)
echo [ERROR] Python 3.10 to 3.14 (64-bit) is required and was not found.
echo         1. Download Python 3.12 from https://www.python.org/downloads/windows/
echo         2. In the installer tick "Add python.exe to PATH" (the "py" launcher is installed too).
echo         3. Close this window and double-click RUN.bat again.
goto :fail

:no_folder
echo [ERROR] Cannot open the project folder "%~dp0".
goto :fail

:inside_zip
echo.
echo [ERROR] RUN.bat must be started from the extracted project folder, not from inside the ZIP.
echo         Right-click the ZIP, choose "Extract All...", open the extracted Legal_AI_Project folder,
echo         then double-click RUN.bat.
goto :fail

:fail
echo.
echo ==========================================================================
echo   The launcher stopped. Read the message above, fix it, then run RUN.bat again.
echo   Nothing in the project was changed or deleted.
echo ==========================================================================
pause
endlocal
exit /b 1
