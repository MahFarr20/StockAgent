@echo off
setlocal
cd /d "%~dp0" || goto failed
set "PYTHONPATH=%~dp0src"

py -3 -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1
if not errorlevel 1 (
    set "PY=py -3"
    goto run
)
python -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1
if not errorlevel 1 (
    set "PY=python"
    goto run
)
echo Python 3.11 or newer is required. Install Python or check your PATH.
goto failed

:run
echo Importing fictional demo data...
%PY% -m stockagent.store_cli --db private/stockagent-demo.sqlite import examples/synthetic_daily_history.csv --ticker DEMO-A --as-of 2026-12-30T14:30:00+02:00
if errorlevel 1 goto failed
echo Generating offline demo dashboard...
%PY% -m stockagent.dashboard --db private/stockagent-demo.sqlite --output reports/stockagent-demo.html --as-of 2026-12-30T14:30:00+02:00
if errorlevel 1 goto failed
start "" "%~dp0reports\stockagent-demo.html"
if errorlevel 1 goto failed
exit /b 0

:failed
echo StockAgent could not start. See the error above.
pause
exit /b 1
