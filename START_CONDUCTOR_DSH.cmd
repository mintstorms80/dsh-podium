@echo off
rem Double-click: starts DeepSeek Harness (DSH) with the podium roles: strategist (conductor), card engineer, worker, helpers.
rem   1. refreshes the DSH presets in ~/.dsh/cordis.patch.yml (backup first) and the Oh My Claude engine mode;
rem   2. puts the first message (go) on the clipboard and opens DSH.
rem Project: drag its folder onto this file, or set AW_PROJECT in %USERPROFILE%\.dsh\aw-kit\podium.env.
rem READ SECURITY.md FIRST: this start turns the DSH sandbox off (DSH_PERMISSION_MODE=danger-full-access).
setlocal
chcp 65001 >nul
set "PROJ=%~1"
set "CONF=%USERPROFILE%\.dsh\aw-kit\podium.env"
if not exist "%USERPROFILE%\.dsh\aw-kit\sync_aw_presets.py" (echo Not installed yet: double-click INSTALL.cmd first. & pause & exit /b 1)
if "%PROJ%"=="" for /f "usebackq tokens=1,* delims==" %%A in ("%CONF%") do if "%%A"=="AW_PROJECT" set "PROJ=%%B"
if "%PROJ%"=="" set /p "PROJ=Project folder (full path): "
if not exist "%PROJ%\tools\aw.py" (echo Not an awkit project, tools\aw.py is missing: %PROJ% & echo Get the kit: https://github.com/mintstorms80/AWKIT & pause & exit /b 1)
set "DSH=%LOCALAPPDATA%\Programs\DeepSeek Harness\DeepSeek Harness.exe"
if not exist "%DSH%" (echo DeepSeek Harness is not installed: %DSH% & pause & exit /b 1)
rem A running DSH keeps its old environment, so it must be closed first.
"%SystemRoot%\System32\tasklist.exe" /FI "IMAGENAME eq DeepSeek Harness.exe" 2>nul | "%SystemRoot%\System32\find.exe" /I "DeepSeek Harness.exe" >nul && (
  echo DeepSeek Harness is running. Quit it completely ^(also from the tray^), then double-click this file again.
  pause & exit /b 1
)
rem Only for this DSH process: stale ANTHROPIC_* user variables would send Claude Code to another gateway.
set "ANTHROPIC_BASE_URL="
set "ANTHROPIC_AUTH_TOKEN="
set "ANTHROPIC_API_KEY="
set "ANTHROPIC_TARGET_API_URL="
rem Claude roles need a live Claude Code subscription login (Log out in Oh My Claude deletes it).
if not exist "%USERPROFILE%\.claude\.credentials.json" (
  echo Claude Code is not logged in. A browser opens: sign in with your Claude account, then come back here.
  call "%USERPROFILE%\.local\bin\claude.exe" auth login --claudeai
)
if not exist "%USERPROFILE%\.claude\.credentials.json" (echo Claude login did not finish - DSH was not started. & pause & exit /b 1)
rem The generator needs PyYAML: the first python on PATH (Python312) has none, so take the first one that imports it.
set "PY="
for %%P in ("%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe" "%LOCALAPPDATA%\Python\bin\python.exe" "%LOCALAPPDATA%\Programs\Python\Python312\python.exe") do (
  if not defined PY if exist "%%~P" "%%~P" -c "import yaml" >nul 2>&1 && set "PY=%%~P"
)
if not defined PY for /f "delims=" %%P in ('where python 2^>nul') do if not defined PY "%%P" -c "import yaml" >nul 2>&1 && set "PY=%%P"
if not defined PY (echo No Python with PyYAML found - DSH was not changed. & pause & exit /b 1)
call "%PY%" "%USERPROFILE%\.dsh\aw-kit\sync_aw_presets.py" --project "%PROJ%" || (echo Preset sync FAILED - DSH was not changed. & pause & exit /b 1)
rem The conductor starts the chain when the first message is just: go
echo go| clip
rem No Windows sandbox for this DSH process. Measured 2026-12-20: under the default
rem workspace-write restricted token Git Bash dies with "couldn't create signal pipe, Win32 error 5", so gate.sh cannot run.
set "DSH_PERMISSION_MODE=danger-full-access"
rem Optional: with the billion-context plugin installed, Claude Code (the Oh My Claude roles) goes through billion-context, so its compression
rem (compress.maxContextLimit in %USERPROFILE%\.config\billion-context\billion-context.json) also folds Opus/Sonnet.
rem DSH itself spawns the plugin's "dsh lane" proxy (port in port-zone.json, 18787). This launcher must NOT start one:
rem measured 2026-12-21, a proxy started here held the port with no lane, DSH's own lane refused to spawn
rem ("refusing to spawn a second writer") and the context panel said "not bound to a bili proxy".
set "BILI_PORT=18787"
for /f "delims=" %%P in ('powershell -NoProfile -Command "try{(Get-Content -Raw $env:USERPROFILE\.local\state\billion-context\port-zone.json|ConvertFrom-Json).lanes.dsh}catch{}"') do if not "%%P"=="" set "BILI_PORT=%%P"
rem DSH is closed here, so any billion-context proxy still running is an orphan that would block the lane: stop it.
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='node.exe'\" | Where-Object { $_.CommandLine -match 'billion-context.dist.index\.js start' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force; 'stopped orphan billion-context proxy pid ' + $_.ProcessId }"
set "ANTHROPIC_BASE_URL="
if exist "%USERPROFILE%\.dsh\profiles\desktop\node_modules\billion-context\dist\index.js" if not "%AW_NO_BILI%"=="1" set "ANTHROPIC_BASE_URL=http://127.0.0.1:%BILI_PORT%"
start "" "%DSH%"
if defined ANTHROPIC_BASE_URL (
  set "UP="
  for /l %%i in (1,1,20) do if not defined UP (
    "%SystemRoot%\System32\curl.exe" -s -m 2 http://127.0.0.1:%BILI_PORT%/__bili/status 2>nul | "%SystemRoot%\System32\find.exe" "version" >nul && set "UP=1" || "%SystemRoot%\System32\ping.exe" -n 3 127.0.0.1 >nul
  )
  if defined UP (echo billion-context: DSH lane proxy ON at 127.0.0.1:%BILI_PORT% - Claude roles go through it.) else (
    echo WARNING: the billion-context proxy did not come up in 60 s. Claude roles cannot connect.
    echo Close DSH and run this file again; if it repeats: set AW_NO_BILI=1 before running it ^(Claude goes direct^).
  )
) else echo billion-context: off - Claude roles go direct to Anthropic.
echo.
echo Project : %PROJ%
echo In DeepSeek Harness:
echo   1. New session in ANY project folder ^(a kit project, or any repo^). Preset AW Strategist and Oh My Claude Opus are preselected.
echo   2. Type go and press Enter ^(or Ctrl+V^). The strategist plans, then starts card engineer, worker and helpers itself.
echo.
pause
