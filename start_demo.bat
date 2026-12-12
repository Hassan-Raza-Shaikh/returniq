@echo off
echo Starting ReturnIQ Demo Server on http://127.0.0.1:8000 ...
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    .venv\Scripts\pip install -r backend\requirements.txt
)
cd backend
..\.venv\Scripts\uvicorn app.main:app --host 127.0.0.1 --port 8000
