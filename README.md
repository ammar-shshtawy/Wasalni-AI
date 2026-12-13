# Wasalni AI

An Arabic transportation route planner for Greater Cairo. It uses a graph of stops and connections to recommend routes based on time, estimated fare and transfers.

## Technologies
- Python, FastAPI and SQLite
- Vue.js, Vite and Leaflet
- GTFS transport data
- State-aware route search; separate A*, UCS and Greedy comparison

## Run locally (Windows PowerShell)

From the project root:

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

Open http://127.0.0.1:5173.

API documentation: http://127.0.0.1:8000/docs.

## AI Search Visualization

`POST /api/routes/visualize` returns the actual search trace and statistics for the existing algorithms.

Supported algorithms:
- State-aware A*
- A*
- Uniform Cost Search (UCS)
- Greedy Best-First Search

The trace is capped by `max_trace_events` (default 5,000, maximum 20,000). The metadata indicates whether the returned trace is partial.

Existing route endpoints are unchanged.

## Project Presentation

[View Project Presentation (PDF)](docs/Wasalni_AI_Presentation.pdf)

## Project Documentation

See `docs/PROJECT_NOTES.md` for project structure and the final manual test checklist.

## Tests

From the project root:

```powershell
$env:PYTHONPATH="backend"
python -m pytest backend/tests -q
cd frontend
npm run build
```

## Limitations

- Coverage is Greater Cairo only.
- Fares, waiting times and walking links may be estimates.
- Metro fares are dataset values; inter-line ticket integration is not modeled.
- Map geometry connects stops rather than following every street.
- There is no live traffic or vehicle tracking.
- Recommendations are not guaranteed globally optimal for all objectives.
- Some stations may be unreachable, and long searches may take several seconds.
- GPS requires browser permission and a secure context outside localhost.
- Internet access is needed for map tiles.
- Trip completion is manual, not live vehicle tracking.

The supplied database belongs at `data/database/wasalni.db`. Keep a backup and distribute it separately if permitted by its data license.