@echo off
REM ============================================================
REM  One-click runner for the E-Commerce Customer & Sales Analytics project
REM  Double-click this file. Output is also saved to logs\run_log.txt
REM ============================================================
setlocal EnableDelayedExpansion
cd /d "%~dp0"
if not exist logs mkdir logs
echo Running... this takes 2-5 minutes the first time (installing libraries).
echo Progress is being written to logs\run_log.txt
call :main > logs\run_log.txt 2>&1
type logs\run_log.txt
echo.
echo Finished. Press any key to close this window.
pause > nul
exit /b

:main
echo ==== Run started %DATE% %TIME% ====
set "PY="
REM --- find a working Python 3.10+ (py launcher, PATH, or Anaconda/Miniconda)
for %%C in ("py -3" "python" "%USERPROFILE%\anaconda3\python.exe" "%LOCALAPPDATA%\anaconda3\python.exe" "%USERPROFILE%\AppData\Local\anaconda3\python.exe" "C:\ProgramData\anaconda3\python.exe" "C:\ProgramData\Anaconda3\python.exe" "%USERPROFILE%\miniconda3\python.exe" "%LOCALAPPDATA%\miniconda3\python.exe" "C:\ProgramData\miniconda3\python.exe") do (
  if not defined PY (
    %%~C -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" > nul 2>&1
    if !errorlevel! == 0 set "PY=%%~C"
  )
)
if not defined PY (
  echo RESULT: FAILED - no Python 3.10+ found. Install Python 3.12 from python.org with "Add python.exe to PATH" ticked.
  exit /b 1
)
echo Using Python: %PY%
%PY% --version

REM --- private environment for this project
if not exist .venv\Scripts\python.exe (
  echo Creating virtual environment .venv ...
  %PY% -m venv .venv
)
if exist .venv\Scripts\python.exe (
  set "RUN=.venv\Scripts\python.exe"
) else (
  echo Could not create .venv - falling back to %PY%
  set "RUN=%PY%"
)
echo.
echo ==== Installing libraries ====
!RUN! -m pip install --upgrade pip --quiet
!RUN! -m pip install -r requirements.txt --quiet
if errorlevel 1 (
  echo RESULT: FAILED - could not install the libraries in requirements.txt
  exit /b 1
)

echo.
echo ==== Pipeline ====
!RUN! run_pipeline.py
if errorlevel 1 (
  echo Pipeline with notebook failed - retrying without the notebook step
  !RUN! run_pipeline.py --skip-notebook
  if errorlevel 1 (
    echo RESULT: FAILED - pipeline error, see above
    exit /b 1
  )
)

echo.
echo ==== Tests ====
!RUN! -m pytest -q -p no:cacheprovider
if errorlevel 1 (
  echo RESULT: FAILED - some tests failed, see above
  exit /b 1
)

echo.
echo ==== MySQL (optional) ====
if defined MYSQL_PASSWORD (
  !RUN! -m src.load_mysql --run-queries
) else (
  echo Skipped: set MYSQL_PASSWORD and run  python -m src.load_mysql --run-queries  to load MySQL.
)
echo.
echo RESULT: OK
echo ==== Run finished %DATE% %TIME% ====
exit /b 0
