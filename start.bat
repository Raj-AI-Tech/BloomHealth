@echo off
setlocal
echo ======================================================
echo   BloomHealth - Predictive Hospital Intelligence
echo   Starting Backend (FastAPI) and Frontend (Vite)
echo ======================================================

cd /d "%~dp0"

if not exist "backend\.venv\Scripts\python.exe" (
  echo [ERROR] Python virtual environment not found at backend\.venv
  echo Please run setup instructions in README.md first.
  pause
  exit /b 1
)

echo [1/3] Initializing SQLite database and ML forecasting model...
backend\.venv\Scripts\python.exe scripts\initialize_database.py
if errorlevel 1 (
  echo [ERROR] Database initialization failed.
  pause
  exit /b 1
)

echo [2/3] Launching FastAPI backend on http://127.0.0.1:8000 ...
start "BloomHealth Backend (FastAPI)" cmd /k "cd /d "%~dp0backend" && .venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000"

echo [3/3] Launching React frontend on http://localhost:5173 ...
start "BloomHealth Frontend (Vite)" cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo.
echo BloomHealth is starting!
echo   Frontend: http://localhost:5173
echo   API Docs: http://127.0.0.1:8000/docs
echo.
endlocal
