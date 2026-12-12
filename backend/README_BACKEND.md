# Wasalni AI — Backend

FastAPI serves the transport network, route recommendations, algorithm comparison and disruption management. SQLite data is supplied at `data/database/wasalni.db` and is resolved relative to the project, not a machine-specific path.

## Run and test

From the project root, with the Python environment activated:

```powershell
python -m pip install -r backend/requirements.txt
python -m uvicorn app.main:app --app-dir backend --reload
```

In another terminal with the environment activated:

```powershell
$env:PYTHONPATH = "$PWD\backend"
python -m pytest backend/tests -v
```

API documentation: http://127.0.0.1:8000/docs.

## API overview

- GET `/health`, `/api/areas`, `/api/stops`, `/api/lines`.
- POST `/api/routes/search`, `/api/routes/alternatives`, `/api/routes/compare`, `/api/routes/simulate`.
- GET/POST `/api/disruptions/`, POST `/api/disruptions/{disruption_id}/deactivate`, POST `/api/disruptions/replan`.

## Search and limitations

The main planner uses state-aware A* with a reverse travel-time lower bound, cached fare rules and deduplicated edges. The old fixed 25,000-expansion cutoff is removed. One label is retained per search state; budget search compares feasible candidates and verifies final fare. Results are approximate for multi-criteria and budget objectives. Separate A*, UCS and Greedy implementations provide a static edge-cost benchmark. Alternatives are distinct objective results, not exhaustive.

Metro fares use dataset rules per line boarding; inter-line ticket integration is not modeled. Road fares, walking links and waiting times are estimates. Disruptions affect individual connection records; parallel trips may remain available. Simulation is temporary; saved disruptions change the shared database. The supplied snapshot contains an inactive disruption record.

For hosting, follow the root README. The demo API has no authentication; restrict access before exposing it publicly. Keep the database and its parent directory writable by the backend service account, and back it up before tests that modify disruptions.
