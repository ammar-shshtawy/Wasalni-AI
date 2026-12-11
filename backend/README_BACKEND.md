# Wasalni backend update
Merge backend into existing project. Keep data and .venv. From project root run:
`python -m pytest backend/tests/test_final_backend.py -q` with `$env:PYTHONPATH="backend"` first in PowerShell.
Start: `python -m uvicorn app.main:app --app-dir backend --reload`.
API docs: http://127.0.0.1:8000/docs
Routing uses bounded state-aware UCS (four labels per boarding state, 25,000 expansions), so cheapest/budget/custom are approximate and long searches can hit a limit. Metro fare is from the dataset, charged per line boarding; inter-line ticket integration is not modeled. Road fares and walking links are estimates. Waits are average half-headway, not live timetables. Geometry connects stop coordinates, not road shapes. Disruptions affect individual connection records; parallel trips may remain available. Algorithm comparison is a separate static edge-cost benchmark. Alternatives are distinct objective results, not exhaustive. No live tracking. Data coverage Greater Cairo only. No authentication for demo API. CORS permits local Vue development.
