@echo off
rem Target-XS - factory backup / restore / Smoketest flashing (Windows)
rem Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
rem (C) 2026 Thomas Walloschke, secon trust consult
rem   factory.cmd ports                      the serial ports; the board is marked
rem   factory.cmd backup                     the one board found, or: factory.cmd backup --port COM5
rem   factory.cmd list
rem   factory.cmd flash ws43b                refused without a backup of exactly this board
rem   factory.cmd settime                    set the board's clock from this PC; says how it was found
rem   factory.cmd options                    look for parts added to the board, keep the result there
rem   factory.cmd recal                      erase the stored touch calibration; the board calibrates again
rem   factory.cmd onboard                    a new board: opens a page in the browser that gets to know it; an app only after a backup
rem   factory.cmd studio                     no board needed: the Smoketest in the browser, its files beside it: change, save, see
rem   factory.cmd studio ..\my-app           the same for your own app
rem   factory.cmd restore backups\<file>.bin
rem How much it says: -q / --quiet only errors and the exit code (questions are still asked); nothing: one
rem line per step and the result; -v / --verbose also everything pip and esptool say, with progress bars.
rem TGXS_VERBOSITY=quiet^|normal^|verbose sets it for a chain; -q / -v on the command line win.
rem Everything stays in this folder: the Python environment in _local\venv, pip's download cache in
rem _local\pip-cache, backups in backups\. Nothing goes into AppData or the registry; nothing starts by
rem itself. A missing Python is installed with winget for the current user, after asking. Packages with
rem compiled parts come only as ready-made wheels: no C compiler needed.
rem Optional, set by you: TGXS_ENV=<folder> keeps the environment there (in <folder>\tgxs-venv), so a new
rem release uses it again as long as tools\requirements.txt is the same. Without it nothing is kept
rem outside this folder.
setlocal EnableExtensions
set "HERE=%~dp0"
set "VB=normal"
if defined TGXS_VERBOSITY set "VB=%TGXS_VERBOSITY%"
for %%a in (%*) do (
    if /i "%%~a"=="-q" set "VB=quiet"
    if /i "%%~a"=="--quiet" set "VB=quiet"
    if /i "%%~a"=="-v" set "VB=verbose"
    if /i "%%~a"=="--verbose" set "VB=verbose"
)
set "BASE=%HERE%_local"
if defined TGXS_ENV set "BASE=%TGXS_ENV%"
set "VENV=%BASE%\tgxs-venv"
if not defined TGXS_ENV set "VENV=%HERE%_local\venv"
rem one folder for Windows and WSL: that one is Linux' own
if exist "%VENV%\bin\" set "VENV=%VENV%-win"
set "PIP_CACHE_DIR=%BASE%\pip-cache"
set "VPY=%VENV%\Scripts\python.exe"
set "READY=%VENV%\tgxs-requirements.txt"
if exist "%READY%" fc /b "%READY%" "%HERE%tools\requirements.txt" >nul 2>&1 && goto :run
call :say factory: first start - setting up the Python environment for the tools, one time only
call :say          where:    %VENV%
if defined TGXS_ENV call :say          TGXS_ENV is set: a later release with the same packages uses it again
rem an environment left half-made, or made for other packages, is made anew (only our own folder)
if exist "%VENV%" (
    call :say factory: the environment there is incomplete or for other packages - making it anew
    rmdir /s /q "%VENV%"
)
call :say factory: step 1 of 3 - looking for Python 3.10 or newer
set "PY="
for /f "delims=" %%p in ('py -3 -c "import sys;v=sys.version_info[:2];print(sys.executable if max(v,(3,10))==v else str())" 2^>nul') do set "PY=%%p"
if not defined PY for /f "delims=" %%p in ('python -c "import sys;v=sys.version_info[:2];print(sys.executable if max(v,(3,10))==v else str())" 2^>nul') do set "PY=%%p"
if not defined PY (
    where winget >nul 2>&1 || (echo factory: Python 3.10 or newer is missing - install it from https://www.python.org/downloads/windows/ 1>&2 & exit /b 1)
    choice /m "Install Python 3.13 with winget for the current user"
    if errorlevel 2 exit /b 1
    winget install -e --id Python.Python.3.13 --scope user --silent --accept-package-agreements --accept-source-agreements
    for /d %%d in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%d\python.exe" set "PY=%%d\python.exe"
)
if not defined PY (echo factory: no Python found - open a new console and run this again 1>&2 & exit /b 1)
call :say          found:    %PY%
call :say factory: step 2 of 3 - making the environment
"%PY%" -m venv "%VENV%" || (echo factory: could not make the environment 1>&2 & exit /b 1)
call :say factory: step 3 of 3 - loading the packages from the internet: esptool, pyserial, PyYAML, jsonschema, tzlocal
call :say          and what they need; this takes a minute or two, each package is shown as it comes
set "REQ=%HERE%tools\requirements.txt"
set "BIN=PyYAML,cryptography,cffi,tibs,rpds-py"
rem no parenthesised blocks here: a folder like "Program Files (x86)" would end them
if /i "%VB%"=="verbose" goto :pipverbose
if /i "%VB%"=="quiet" goto :pipquiet
"%VPY%" -m pip install --disable-pip-version-check --progress-bar off --only-binary=%BIN% -r "%REQ%" | findstr /b /c:"Collecting" /c:"Successfully"
goto :pipcheck
:pipverbose
"%VPY%" -m pip install --disable-pip-version-check --only-binary=%BIN% -r "%REQ%"
goto :pipcheck
:pipquiet
"%VPY%" -m pip install -q --disable-pip-version-check --only-binary=%BIN% -r "%REQ%"
:pipcheck
"%VPY%" -c "import esptool, serial, yaml, jsonschema, tzlocal, tzdata" 2>nul || goto :pipfail
copy /y "%HERE%tools\requirements.txt" "%READY%" >nul
call :say factory: environment ready - from now on this step is skipped
goto :run
:pipfail
echo factory: the packages could not be installed with this Python ^(%PY%^). 1>&2
echo          No ready-made package for this Python version and processor - a Python 3.12 or 3.13 helps: 1>&2
echo          winget install -e --id Python.Python.3.13 --scope user, then run this again. 1>&2
rmdir /s /q "%VENV%"
exit /b 1
:run
set "TGXS_VERBOSITY=%VB%"
"%VPY%" "%HERE%tools\factory.py" %*
exit /b %errorlevel%
:say
if /i not "%VB%"=="quiet" echo %*
exit /b 0
