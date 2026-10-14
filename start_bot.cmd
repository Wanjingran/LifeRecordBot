@echo off
setlocal
set "ROOT=%~dp0"
set "PYW=%ROOT%.venv\Scripts\pythonw.exe"
if not exist "%PYW%" set "PYW=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\pythonw.exe"
if not exist "%PYW%" for %%I in (pythonw.exe) do set "PYW=%%~$PATH:I"
if not defined PYW (
  echo Python was not found. Install Python or create .venv first.
  pause
  exit /b 1
)
start "" /d "%ROOT%" "%PYW%" "%ROOT%bot.py"
endlocal
