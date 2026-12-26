@echo off
rem Target-XS - factory backup / restore / Smoketest flashing (Windows)
rem Version: P1V1R1 | Magic: TGXS-P1V1R1-20261225 | ID: P=TGXS O=SECON-TC U=<login at runtime>
rem (C) 2026 Thomas Walloschke, secon trust consult
rem   factory.cmd ports                      the serial ports; the board is marked
rem   factory.cmd backup                     the one board found, or: factory.cmd backup --port COM5
rem   factory.cmd list
rem   factory.cmd flash ws43b                refused without a backup of exactly this board
rem   factory.cmd restore backups\<file>.bin
rem Everything stays in this folder: the Python environment in _local\venv, backups in backups\.
rem Nothing goes into AppData or the registry; nothing starts by itself. A missing Python is installed
rem with winget for the current user, after asking. Packages with compiled parts come only as
rem ready-made wheels: no C compiler needed.
setlocal EnableExtensions
set "HERE=%~dp0"
set "VENV=%HERE%_local\venv"
set "VPY=%VENV%\Scripts\python.exe"
set "READY=%VENV%\tgxs-ready-P1V1R1.txt"
if exist "%READY%" goto :run
rem an environment left half-made by an earlier attempt is made anew (only our own folder)
if exist "%VENV%" (echo factory: the environment in %VENV% is incomplete - making it anew & rmdir /s /q "%VENV%")
set "PY="
for /f "delims=" %%p in ('py -3 -c "import sys;v=sys.version_info[:2];print(sys.executable if max(v,(3,10))==v else str())" 2^>nul') do set "PY=%%p"
if not defined PY for /f "delims=" %%p in ('python -c "import sys;v=sys.version_info[:2];print(sys.executable if max(v,(3,10))==v else str())" 2^>nul') do set "PY=%%p"
if not defined PY (
    where winget >nul 2>&1 || (echo factory: Python 3.10 or newer is missing - install it from https://www.python.org/downloads/windows/ & exit /b 1)
    choice /m "Install Python 3.13 with winget for the current user"
    if errorlevel 2 exit /b 1
    winget install -e --id Python.Python.3.13 --scope user --silent --accept-package-agreements --accept-source-agreements
    for /d %%d in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%d\python.exe" set "PY=%%d\python.exe"
)
if not defined PY (echo factory: no Python found - open a new console and run this again & exit /b 1)
echo factory: making the environment %VENV% with %PY%
"%PY%" -m venv "%VENV%" || (echo factory: could not make the environment & exit /b 1)
"%VPY%" -m pip install -q --disable-pip-version-check --only-binary=PyYAML,cryptography,cffi,tibs,rpds-py -r "%HERE%tools\requirements.txt"
if errorlevel 1 (
    echo factory: the packages could not be installed with this Python ^(%PY%^).
    echo          No ready-made package for this Python version and processor - a Python 3.12 or 3.13 helps:
    echo          winget install -e --id Python.Python.3.13 --scope user, then run this again.
    rmdir /s /q "%VENV%"
    exit /b 1
)
echo Target-XS P1V1R1: environment complete> "%READY%"
:run
"%VPY%" "%HERE%tools\factory.py" %*
exit /b %errorlevel%
