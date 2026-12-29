@echo off
title Travel Fusion - Import India places from OpenStreetMap
REM Optional. Re-downloads every hotel, restaurant, hospital, petrol pump and attraction in India from
REM OpenStreetMap and updates the database. Only needed to refresh the data (it is already imported).
REM Needs the database running (1-start-database.cmd). Takes roughly 30-60 minutes.

cd /d "%~dp0..\backend"
echo This refreshes all 36 states/UTs from OpenStreetMap (about 30-60 minutes).
echo Make sure the database window is open.
choice /m "Continue"
if errorlevel 2 exit /b 0

".venv\Scripts\python.exe" scripts\import_osm_places.py --refresh
echo.
echo Import finished. Any failed states are listed above; re-run them with:
echo   backend\.venv\Scripts\python.exe backend\scripts\import_osm_places.py --states IN-XX
pause
