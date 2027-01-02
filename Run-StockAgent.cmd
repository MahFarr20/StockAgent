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
%PY% -m stockagent.portfolio_app
if errorlevel 1 goto failed
exit /b 0

:failed
echo StockAgent could not start. See the error above.
pause
exit /b 1
