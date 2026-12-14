@echo off
rem XCOM Map Workshop's map maker: the commands an agent runs to make, check and hand over maps, run with the
rem editor's own Python from any folder. "mapmaker.cmd init <a new folder>" makes a workspace there (with a
rem mapmaker.cmd of its own); "mapmaker.cmd --help" lists the commands. The caller's folder, the arguments and the
rem command's exit status are kept as they are.
if not exist "%~dp0python\python.exe" goto nopython
"%~dp0python\python.exe" -B "%~dp0tools\mapmaking\mapmaker.py" %*
exit /b %ERRORLEVEL%

:nopython
echo The editor's Python is missing: "%~dp0python\python.exe" 1>&2
echo Install the editor again, or unpack the whole release zip again. 1>&2
exit /b 4
