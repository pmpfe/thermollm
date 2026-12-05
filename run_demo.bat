@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if %ERRORLEVEL%==0 (
    py -3 "%~dp0run_demo.py" %*
) else (
    python "%~dp0run_demo.py" %*
)
