@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    where py >nul 2>nul
    if errorlevel 1 (
        python -m venv .venv
    ) else (
        py -3 -m venv .venv
    )
    if not exist ".venv\Scripts\python.exe" goto failed
)
".venv\Scripts\python.exe" -c "import django; assert django.VERSION[:2] == (5, 2)" >nul 2>nul
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m pip install -r requirements-lock.txt
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" manage.py migrate --noinput
if errorlevel 1 goto failed
echo.
echo Blog: http://127.0.0.1:8010/
echo Admin: http://127.0.0.1:8010/admin/
echo Keep this window open. Press Ctrl+C to stop.
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8010
if errorlevel 1 goto failed
exit /b 0
:failed
echo Startup failed. Read the error above and see README.md.
pause
exit /b 1
