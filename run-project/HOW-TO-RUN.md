# How to run Travel Fusion

## Quick start (every time)

1. Open this folder: `E:\Travel Fusion\Travel Fusion\run-project`
2. Double-click **`START-ALL.cmd`**

Three windows open (Database, Backend, Frontend). Leave them open. When the backend is ready,
your browser opens the app at **http://localhost:5173**. The first start takes about a minute
while the AI models load.

**To stop:** close the Database, Backend and Frontend windows.

| What | Address |
|---|---|
| The app | http://localhost:5173 |
| Backend API docs (Swagger) | http://localhost:8000/api/docs |
| Database (MongoDB) | `mongodb://localhost:27018`, database `travel_fusion` |

## Starting the parts one by one

If you'd rather control each part, double-click these in order and wait for each one to be ready:

| Order | File | Ready when the window shows |
|---|---|---|
| 1 | `1-start-database.cmd` | `Starting MongoDB on port 27018…` (the window stays quiet after that, which is normal) |
| 2 | `2-start-backend.cmd` | `Application startup complete.` |
| 3 | `3-start-frontend.cmd` | `Local: http://localhost:5173/` |

Then open http://localhost:5173.

After you change **backend** code, close the Backend window and run `2-start-backend.cmd` again.
It doesn't reload by itself on this PC. Frontend changes show up in the browser right away.

## Why the database runs from this folder

The database is stored on **drive E:** (`mongo-data\`), not in the MongoDB Windows service on C:.
Drive C: is almost full, and MongoDB refuses to run when less than 500 MB is free. `backend\.env`
points at this E: database (`MONGO_URI=mongodb://localhost:27018`). Don't delete the `mongo-data`
folder: it holds all the app's data (users, trips, hotels, and the India places).

## First-time setup (on a new PC)

You only need this if `backend\.venv` or `frontend\node_modules` is missing.

1. Install **Python 3.11**, **Node.js 22**, and **MongoDB Server 8.0**. The scripts expect MongoDB
   at `C:\Program Files\MongoDB\Server\8.0`.
2. Backend packages, in a terminal in the `backend` folder:
   ```
   python -m venv .venv
   .venv\Scripts\pip install -r requirements.txt
   ```
3. Copy `backend\.env.example` to `backend\.env`, fill in the keys, and set
   `MONGO_URI=mongodb://localhost:27018`.
4. Frontend packages: `3-start-frontend.cmd` runs `npm install` automatically the first time.
5. Start the project with `START-ALL.cmd`, then load the data. With the database running, in the
   `backend` folder:
   ```
   .venv\Scripts\python.exe scripts\seed_landmarks.py
   .venv\Scripts\python.exe scripts\seed_tourist_places.py
   .venv\Scripts\python.exe scripts\import_osm_places.py
   ```
   The last command downloads every hotel, restaurant, hospital, petrol pump and attraction in
   India from OpenStreetMap. It takes about 30–60 minutes.

## Refreshing the India places data (optional)

Double-click **`import-india-places.cmd`** while the database is running. It re-downloads every
hotel, restaurant, hospital, petrol pump and attraction in India from OpenStreetMap and updates
the database (about 30–60 minutes). Running it again never creates duplicates. If a state fails
because the public OpenStreetMap server is busy, retry just that state, for example:

```
backend\.venv\Scripts\python.exe backend\scripts\import_osm_places.py --states IN-KA
```

## Troubleshooting

| Problem | Fix |
|---|---|
| Database window closes immediately | Open `mongo-data\mongod.log`. If port 27018 is already in use, a database is probably already running, so just start the backend. |
| Backend shows `OutOfDiskSpace` | The backend is pointing at the C: database. Check that `backend\.env` has `MONGO_URI=mongodb://localhost:27018`. |
| Backend shows `Address already in use` / port 8000 | A backend is already running. Close the old Backend window first. |
| App shows "Network Error" or empty pages | The backend isn't running or is still loading. Check the Backend window for `Application startup complete.` |
| Maps or Explore are empty for an area | Zoom in further; places appear from zoom level 11–12. |
