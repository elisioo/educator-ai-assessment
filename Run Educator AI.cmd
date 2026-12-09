@echo off
setlocal

if exist "%~dp0.venv\Scripts\python.exe" (
    "%~dp0.venv\Scripts\python.exe" "%~dp0app.py"
    goto done
)

python.exe --version >nul 2>&1
if errorlevel 1 (
    py.exe "%~dp0app.py"
) else (
    python.exe "%~dp0app.py"
)

:done
set "app_exit_code=%errorlevel%"
if not "%app_exit_code%"=="0" pause
exit /b %app_exit_code%
