# Wasalni AI

An Arabic transportation route planner for Greater Cairo. It uses a graph of stops and connections to recommend routes based on time, estimated fare and transfers.

## Technologies
- Python, FastAPI and SQLite
- Vue.js, Vite and Leaflet
- GTFS transport data
- State-aware route search; separate A*, UCS and Greedy comparison

## Run locally (Windows PowerShell)
From the project root, with Python and Node.js installed:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
python -m uvicorn app.main:app --app-dir backend --reload
```

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open http://127.0.0.1:5173. API documentation: http://127.0.0.1:8000/docs.
The supplied database belongs at `data/database/wasalni.db`. Keep a backup. It is excluded from Git by the existing ignore rules; distribute it separately if permitted by its data license.

## Tests
From the project root:

```powershell
$env:PYTHONPATH="backend"
python -m pytest backend/tests -q
cd frontend
npm run build
```

## Limitations
Greater Cairo coverage only. Fares, waits and walking links may be estimates. Map geometry connects stops rather than following every street. Trip completion is manual, not live vehicle tracking. Route recommendations are not guaranteed globally optimal for all objectives. GPS requires browser permission. Internet access is needed for map tiles.

See `docs/PROJECT_NOTES.md` for structure and the final manual test checklist.
