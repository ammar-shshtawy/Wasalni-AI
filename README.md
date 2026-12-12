# Wasalni AI | وصلني

Wasalni AI is an academic intelligent transportation route planner for Greater Cairo. It helps passengers choose a journey based on travel time, estimated fare, transfers and budget using a graph of public transport stops and connections.

## Features

- Arabic interface with station search, map selection and location-based station selection.
- Fastest, cheapest, minimum-transfer, balanced and custom-weight route recommendations.
- Budget-aware search, alternative routes, fare breakdown and journey explanations.
- Metro, road transport and estimated walking connections.
- Interactive map, journey instructions and manual trip progress.
- A*, Uniform Cost Search (UCS) and Greedy Best-First Search comparison.
- Delay and closure simulation, saved disruptions and route replanning.

## Technologies

Python, FastAPI, SQLite, Vue 3, Vite, Leaflet and OpenStreetMap. The main planner uses goal-directed state-aware A* with bounded labels; the three comparison algorithms are separate static edge-cost searches.

## Data

The repository includes `data/database/wasalni.db`, a ready-to-use SQLite database containing 3,105 stops, 43,387 stored connections and 1,013 transport lines. The graph builder adds estimated walking links. Metro fares use imported GTFS fare rules; road fares are estimated in code. No separate database server or GTFS import is required to run the supplied snapshot. The original GTFS archives are not included. Keep a backup of the database and confirm data redistribution and hosting rights before public publication. The database is already tracked in the supplied repository despite the ignore rule for generated database files.

## Local setup (Windows PowerShell)

Install Python 3.12 and Node.js 20 or newer (a supported LTS release is recommended). Open a terminal in the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
python -m uvicorn app.main:app --app-dir backend --reload
```

In a second terminal, from the project root:

```powershell
cd frontend
npm ci
npm run dev
```

Open http://127.0.0.1:5173. API documentation: http://127.0.0.1:8000/docs. Keep both terminals running. Internet access is required for dependency installation and online map tiles.

## Server deployment

Recommended: serve the built frontend and proxy the API under the same HTTPS origin. This avoids cross-origin configuration changes and supports browser geolocation.

1. Copy the complete repository, including `data/database/wasalni.db`, to the server. Preserve the directory structure. Give the backend service account write access to the database and its parent directory; keep the database outside the public web root.
2. Create a Python virtual environment, install `backend/requirements.txt`, and start the backend from the project root using the environment's Python:
   ```sh
   python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
   ```
   Use a service manager to keep it running; do not use `--reload` in deployment.
3. In `frontend`, run `npm ci` and `npm run build`. Leave `VITE_API_BASE` unset for same-origin hosting. Serve `frontend/dist` as static files.
4. Configure the web server or reverse proxy to forward `/api/` and `/health` to `http://127.0.0.1:8000`, preserving the request paths. Serve the frontend at `/`. Vite's development proxy does not apply to the production build.
5. Enable HTTPS and allow sufficient upstream response time for long journeys and alternative searches. Check `/health`, `/api/stops?limit=1`, and a complete journey in the browser.

This is a classroom demo, not a hardened public service. The API has no authentication and saved disruption endpoints modify shared data. Use restricted access for the demo or add appropriate access controls before public exposure. Keep backups and apply request limits appropriate to server capacity. External hosting has not yet been verified.

## Tests

From the project root in the activated Python environment:

```powershell
$env:PYTHONPATH = "$PWD\backend"
python -m pytest backend/tests -v
cd frontend
npm ci
npm run build
```

On Linux/macOS use `PYTHONPATH=backend python -m pytest backend/tests -v` from the project root. Use a backup/test database for disruption tests. The owner has tested the website locally; repeat the checks on the deployed server. See `docs/PROJECT_NOTES.md` for the manual checklist.

## Limitations

Coverage is Greater Cairo only. Road fares, waiting times and walking links are estimates; metro fares are dataset values and inter-line ticket integration is not modeled. Map lines connect stops rather than tracing every street. There is no live traffic or vehicle tracking. The previous fixed 25,000-expansion cutoff has been removed, but bounded labels and budget candidate selection mean recommendations are not guaranteed globally optimal. Some stations may be unreachable, and long searches may take several seconds. GPS requires browser permission and a secure context outside localhost.

## Project Presentation

[View Project Presentation (PDF)](docs/Wasalni_AI_Presentation.pdf)
