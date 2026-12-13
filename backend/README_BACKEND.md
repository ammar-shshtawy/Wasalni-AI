# Wasalni Backend

FastAPI backend for the Wasalni AI transportation route planner.

## Run

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
python -m uvicorn app.main:app --app-dir backend --reload
```

API documentation: http://127.0.0.1:8000/docs

## Route APIs

- `POST /api/routes/search`: existing route-search endpoint.
- `POST /api/routes/alternatives`: existing alternative-route endpoint.
- `POST /api/routes/compare`: existing A*, UCS and Greedy comparison endpoint.
- `POST /api/routes/simulate`: existing disruption simulation endpoint.
- `POST /api/routes/visualize`: additive AI Search Visualization endpoint; returns route, actual trace events and search statistics.

## AI Search Visualization

Example request:

```json
{
  "start": 1,
  "goal": 302,
  "objective": "fastest",
  "algorithm": "state_aware_astar",
  "max_trace_events": 5000
}
```

Supported algorithms: `state_aware_astar`, `astar`, `ucs`, `greedy`. The state-aware planner supports the existing `fastest`, `cheapest`, `balanced`, `minimum_transfers`, `custom`, weights and budget options. The separate legacy A*, UCS and Greedy implementations are time-based; they do not accept fare, budget or custom-objective preferences.

The response includes `route`, `trace`, `statistics` and `trace_metadata`. Trace events are recorded from the algorithm's actual queue expansions and neighbor evaluations. `max_trace_events` defaults to 5,000 and is capped at 20,000 to bound response memory. If the trace is capped, `trace_metadata.truncated` is true and `total_events` reports the actual total; aggregate statistics are counted independently of the response cap.

G/H/F meanings reflect each implementation: State-aware A* uses accumulated weighted cost G, its existing reverse-time lower-bound H, and the actual priority-queue value F (the existing unfinished-metro-fare bound can make F differ from G+H). A* uses its current duration heuristic; UCS has H=0 and F=G. Greedy only uses geographic H and does not calculate G or F, so those fields are null rather than fabricated.

A no-path search returns `found: false`, `route: null` and the trace accumulated before termination. Unknown station IDs and unsupported algorithm/preference combinations return HTTP 400.

## Existing behavior and limitations

The visualization endpoint is additive. Existing route endpoints and algorithm defaults are unchanged. Road fares, walking links and some waits are estimates; metro fare rules come from the imported dataset. Greater Cairo data coverage only. No live vehicle tracking or API authentication is provided by this academic demo. Configure production CORS, authentication and deployment secrets before public hosting.
