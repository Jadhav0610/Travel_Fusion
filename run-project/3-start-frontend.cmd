@echo off
title Travel Fusion - Frontend (Vite :5173)
REM Starts the React frontend on http://localhost:5173. It forwards /api calls to the backend on :8000.
REM Keep this window open.

cd /d "%~dp0..\frontend"
if not exist "node_modules" (
  echo node_modules not found - installing frontend packages first...
  call npm install || (echo npm install failed & pause & exit /b 1)
)

echo Starting frontend on http://localhost:5173
call npm run dev

echo.
echo Frontend stopped.
pause
