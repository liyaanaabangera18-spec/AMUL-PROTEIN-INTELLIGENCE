@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  py -3 -m venv .venv
  if errorlevel 1 exit /b 1
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 exit /b 1
if not defined ACCESS_DB set ACCESS_DB=access.sqlite
if not defined ACCESS_SOURCES_JSON set ACCESS_SOURCES_JSON=[]
echo Starting Project ACCESS at http://127.0.0.1:8000
python -m uvicorn app:app --host 127.0.0.1 --port 8000
