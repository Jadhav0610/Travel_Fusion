@echo off
title Travel Fusion - Backend (FastAPI :8000)
REM Starts the FastAPI backend on http://localhost:8000 (API docs: http://localhost:8000/api/docs).
REM Needs the database running first (1-start-database.cmd). Keep this window open.

cd /d "%~dp0..\backend"
if not exist ".venv\Scripts\python.exe" (
  echo Python virtual environment not found in backend\.venv
  echo See run-project\HOW-TO-RUN.md, section "First-time setup".
  pause
  exit /b 1
)

echo Starting backend on http://localhost:8000  (first start can take ~1 minute while AI models load)
REM No --reload: file watching doesn't work reliably on this machine. Restart this window after backend code changes.
".venv\Scripts\python.exe" -m uvicorn app.main:app --port 8000

echo.
echo Backend stopped.
pause
