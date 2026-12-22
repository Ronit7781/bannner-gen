@echo off
cd /d "%~dp0"
if not exist .venv (
  python -m venv .venv
  call .venv\Scripts\activate
  pip install -r requirements.txt
) else (
  call .venv\Scripts\activate
)
rem Optional: put your API key alone on one line in a file named key.txt for live mode
if exist key.txt set /p ANTHROPIC_API_KEY=<key.txt
start "" cmd /c "timeout /t 3 >nul & start http://127.0.0.1:8010"
python -m uvicorn app.main:app --port 8010
pause
