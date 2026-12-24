@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
if exist "%SCRIPT_DIR%..\app\scripts\ojp_cli.py" (
  set "OJP_CLI=%SCRIPT_DIR%..\app\scripts\ojp_cli.py"
  if not defined OJP_HOME set "OJP_HOME=%SCRIPT_DIR%.."
) else if exist "%SCRIPT_DIR%..\scripts\ojp_cli.py" (
  set "OJP_CLI=%SCRIPT_DIR%..\scripts\ojp_cli.py"
) else if exist "%SCRIPT_DIR%scripts\ojp_cli.py" (
  set "OJP_CLI=%SCRIPT_DIR%scripts\ojp_cli.py"
) else (
  echo ojp-model: cannot locate scripts\ojp_cli.py 1>&2
  exit /b 127
)
set "PYTHONUTF8=1"
if defined OJP_PYTHON (
  "%OJP_PYTHON%" "%OJP_CLI%" %*
  exit /b %ERRORLEVEL%
)
where py >nul 2>nul
if not errorlevel 1 goto use_py
where python >nul 2>nul
if not errorlevel 1 goto use_python
echo ojp-model: Python 3.10+ was not found; set OJP_PYTHON to a Python 3 executable 1>&2
exit /b 127

:use_py
py -3 "%OJP_CLI%" %*
exit /b %ERRORLEVEL%

:use_python
python "%OJP_CLI%" %*
exit /b %ERRORLEVEL%
