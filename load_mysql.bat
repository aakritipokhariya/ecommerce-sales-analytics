@echo off
REM Loads the cleaned data into MySQL and runs sql\02_kpi_analysis.sql.
REM You will be asked for your MySQL root password (it is not saved anywhere).
cd /d "%~dp0"
if not exist logs mkdir logs
if not exist .venv\Scripts\python.exe (
  echo Run run_project.bat first.
  pause
  exit /b 1
)
echo ============================================================
echo  Type your MySQL root password below and press Enter.
echo  (Nothing appears while you type - that is normal.)
echo ============================================================
.venv\Scripts\python.exe -m src.load_mysql --run-queries > logs\mysql_log.txt 2>&1
if errorlevel 1 (
  echo RESULT: FAILED>> logs\mysql_log.txt
) else (
  echo RESULT: OK>> logs\mysql_log.txt
)
echo.
type logs\mysql_log.txt
echo.
echo Finished. Press any key to close this window.
pause > nul
