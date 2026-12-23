@echo off
rem Double-click: copies tools, roles and missing skills into %USERPROFILE%\.dsh. Backs up what it replaces. Close DSH first.
setlocal
set "PY="
for %%P in ("%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe" "%LOCALAPPDATA%\Python\bin\python.exe" "%LOCALAPPDATA%\Programs\Python\Python312\python.exe") do if not defined PY if exist "%%~P" set "PY=%%~P"
if not defined PY set "PY=python"
"%PY%" "%~dp0install.py" %*
echo.
pause
