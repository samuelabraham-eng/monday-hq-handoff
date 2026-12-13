@echo off
setlocal EnableExtensions DisableDelayedExpansion
rem Keep Python launchers from installing anything on first use.
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"
set "PYLAUNCHER_ALLOW_INSTALL="
set "PYLAUNCHER_ALWAYS_INSTALL="
set "PYTHONPATH="
set "PYTHONHOME="
pushd "%~dp0" || goto :notOpen
if not exist "run.py" goto :missing
if not exist "dashboard\" goto :missing

rem Use absolute install paths. Never look up executables in the ZIP.
set "selector=-3"
for %%P in ("%SystemRoot%\py.exe" "%LocalAppData%\Programs\Python\Launcher\py.exe" "%LocalAppData%\Microsoft\WindowsApps\py.exe") do (
    if exist "%%~fP" (
        "%%~fP" -3 -I -S -B -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1 && (
            set "python=%%~fP"
            goto :launch
        )
    )
)
set "selector="
for /d %%D in ("%LocalAppData%\Programs\Python\Python3*" "%ProgramFiles%\Python3*" "%LocalAppData%\Python\pythoncore-3*") do (
    if exist "%%~fD\python.exe" (
        "%%~fD\python.exe" -I -S -B -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1 && (
            set "python=%%~fD\python.exe"
            goto :launch
        )
    )
)
echo Install Python 3.10 or newer from https://www.python.org/downloads/windows/
echo Then reopen Start Monday.cmd.
goto :failed

:launch
"%python%" %selector% -B run.py --live
if errorlevel 1 (
    echo Monday stopped. Check the message above.
    goto :failed
)
popd
exit /b 0

:missing
popd
:notOpen
echo Right-click the ZIP, choose Extract All, then open Start Monday.cmd there.
goto :wait
:failed
popd
:wait
pause
exit /b 1
