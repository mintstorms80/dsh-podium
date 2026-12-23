@echo off
rem Double-click: PASS/FAIL report of the DSH sessions of the last 24 hours. Reads only. Other period: MEASURE.cmd 6 (hours)
setlocal
set "PYTHONIOENCODING=utf-8"
chcp 65001 >nul
set "PY="
for %%P in ("%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe" "%LOCALAPPDATA%\Python\bin\python.exe" "%LOCALAPPDATA%\Programs\Python\Python312\python.exe") do if not defined PY if exist "%%~P" set "PY=%%~P"
if not defined PY set "PY=python"
"%PY%" "%~dp0tools\measure_day.py" %1
echo.
pause
