@echo off
title Travel Fusion - Launcher
REM Double-click this to start everything: database, backend and frontend each open in their own
REM window, then the app opens in your browser. Close those three windows to stop the project.

set "HERE=%~dp0"

echo [1/3] Starting database...
start "Travel Fusion - Database" cmd /c "%HERE%1-start-database.cmd"

echo        waiting for MongoDB on port 27018...
powershell -NoProfile -Command "$t=0; while(-not (Test-NetConnection 127.0.0.1 -Port 27018 -InformationLevel Quiet -WarningAction SilentlyContinue) -and $t -lt 60){Start-Sleep 1; $t++}; if($t -ge 60){exit 1}"
if errorlevel 1 (
  echo MongoDB did not start within 60 seconds. Check the Database window and mongo-data\mongod.log.
  pause
  exit /b 1
)

echo [2/3] Starting backend...
start "Travel Fusion - Backend" cmd /c "%HERE%2-start-backend.cmd"

echo [3/3] Starting frontend...
start "Travel Fusion - Frontend" cmd /c "%HERE%3-start-frontend.cmd"

echo        waiting for the backend to finish loading (can take ~1 minute)...
powershell -NoProfile -Command "$t=0; while($t -lt 180){ try { $r=Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 http://localhost:8000/api/health; if($r.StatusCode -eq 200){exit 0} } catch {}; Start-Sleep 2; $t+=2 }; exit 1"
if errorlevel 1 echo Backend is taking longer than usual - check the Backend window. Opening the app anyway.

start "" http://localhost:5173
echo.
echo Travel Fusion is running:  http://localhost:5173
echo API docs:                  http://localhost:8000/api/docs
echo To stop: close the Database, Backend and Frontend windows.
timeout /t 10
