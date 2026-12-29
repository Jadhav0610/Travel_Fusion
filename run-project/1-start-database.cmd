@echo off
title Travel Fusion - Database (MongoDB :27018)
REM Starts MongoDB with its data on drive E: (port 27018), which backend\.env points at.
REM Keep this window open while you use the app. Close it (or press Ctrl+C) to stop the database.

set "ROOT=%~dp0.."
if not exist "%ROOT%\mongo-data\db" mkdir "%ROOT%\mongo-data\db"

echo Starting MongoDB on port 27018 (data: %ROOT%\mongo-data\db)
echo Log file: %ROOT%\mongo-data\mongod.log
echo Keep this window open.
"C:\Program Files\MongoDB\Server\8.0\bin\mongod.exe" ^
  --dbpath "%ROOT%\mongo-data\db" ^
  --port 27018 ^
  --bind_ip 127.0.0.1 ^
  --logpath "%ROOT%\mongo-data\mongod.log" ^
  --logappend

echo.
echo MongoDB stopped. If it stopped straight away, see mongo-data\mongod.log
echo (a common cause is another MongoDB already using port 27018).
pause
