@echo off
setlocal
cd /d "%~dp0"
title IEFS - Lisboa Energy Explainability Lab
set "PYTHONUTF8=1"
echo IEFS teaching lab - official package, no administrator privileges.
if exist ".venv\Scripts\python.exe" goto install
where py >nul 2>nul
if errorlevel 1 goto pythonpath
for %%V in (3.12 3.11 3.13 3.10) do (
    py -%%V -c "import sys" >nul 2>nul
    if not errorlevel 1 (
        py -%%V -m venv .venv
        if errorlevel 1 goto failed
        goto install
    )
)
:pythonpath
where python >nul 2>nul
if errorlevel 1 goto failed
python -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" || goto failed
python -m venv .venv || goto failed
:install
if not exist logs mkdir logs
echo Installing from public PyPI. Internet required for installation.
.venv\Scripts\python.exe -m pip install --index-url https://pypi.org/simple -r requirements.txt > logs\install.log 2>&1
if errorlevel 1 goto failed
echo Running experiment. A separate results_run folder will be produced.
.venv\Scripts\python.exe -u run_experiment.py --out results_run > logs\experiment.log 2>&1
if errorlevel 1 goto failed
type logs\experiment.log
echo SUCCESS. See results_run\test_selected.csv and the generated PNG figures.
pause
exit /b 0
:failed
echo FAILED. See logs\install.log and logs\experiment.log; Python 3.12 is recommended.
if exist logs\install.log type logs\install.log
if exist logs\experiment.log type logs\experiment.log
pause
exit /b 1
