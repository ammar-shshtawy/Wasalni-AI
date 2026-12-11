# Wasalni AI frontend
Copy this frontend directory into your existing project root, alongside backend and data. Keep your original database and virtual environment. Do not replace the existing backend.

Terminal 1 (project root, existing Python environment):
```
python -m uvicorn app.main:app --app-dir backend --reload
```
Terminal 2 (project root):
```
cd frontend
npm install
npm run dev
```
Open http://127.0.0.1:5173. Node 20+ recommended. Vite proxies API calls to port 8000. Internet access is needed for npm installation and OpenStreetMap tiles.

## Acceptance checks
- Load areas, stops, lines and health; search and select two distinct stations (also test map selection).
- Search all objectives, custom weights, and budget; check alternatives and route geometry, fare breakdown and explanation.
- Try an insufficient budget, invalid input, unreachable route and disconnected backend.
- Compare A*, UCS and Greedy; verify reported metrics against API response.
- Simulate delay and closure; verify no persistent disruption is created.
- Save a disruption on a positive connection ID, replan, deactivate it and replan again. Use a test database or backup first.
- Check mobile layout and run npm run build.

## Limitations
The backend supports Greater Cairo data only, approximate geometry, bounded search, estimated road fares and waits, no live tracking, and no node expansion trace. Comparison shows actual expanded-node counts, not an invented search animation. Budget fallback uses the cheapest result returned by the bounded planner, not a guaranteed global optimum. No backend changes. The original ZIP lacks the generated database. npm dependencies could not be downloaded in the execution environment, so browser/build and full integration tests remain pending.
