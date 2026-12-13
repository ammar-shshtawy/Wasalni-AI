# AI Search Visualization — Implementation Report

## Scope
Added an independent Vue page/component for the existing `POST /api/routes/visualize` endpoint. No Backend source, routing algorithms, database, existing search endpoints, or route-cost logic were modified.

## Files added
- `frontend/src/AISearchVisualization.vue` — standalone visualization page, graph, playback controls, G/H/F, statistics, and event explanation.
- `frontend/src/searchVisualizationApi.js` — dedicated API service calling the existing shared `api()` helper.

## Files modified
- `frontend/src/App.vue` — adds the visualization component, a launch button in the selected route details, and a navigation tab that appears after opening the visualization.
- `frontend/src/style.css` — adds responsive styles scoped to `.ai-*` classes.

## API contract used
The request is based on `backend/app/schemas/search_visualization.py`:
- `start`, `goal`
- `objective`
- `weights`
- `budget`
- `algorithm`
- `max_trace_events`

Supported algorithms from the schema: `state_aware_astar`, `astar`, `ucs`, `greedy`.

The UI reads the actual response fields used by `backend/app/services/search_visualization_service.py`:
- `algorithm`, `request`, `found`, `route`
- `statistics.expanded_states`, `generated_states`, `search_time_ms`, `path_cost`, `transfers`
- `trace[]` event fields such as `event`, `station_id`, `from_station`, `to_station`, `g`, `h`, `f`, `accepted`, `reason`
- `trace_metadata.returned_events`, `total_events`, `truncated`, `g_h_f_note`

Legacy A*, UCS, and Greedy are disabled in the selector when the chosen preference includes a non-fastest objective, custom weights, or a budget, because the Backend explicitly rejects those combinations. State-aware A* remains available.

## Visualization behavior
- Nodes and examined edges are derived from actual trace events; final route edges are derived from the Backend's actual `route.segments`.
- No synthetic station identities or made-up search events are generated.
- Node positions are a schematic layout because the visualization response does not return geographic coordinates for every trace node. The UI explicitly labels the graph as a schematic, not a geographic map.
- Playback uses the returned trace array only.
- G/H/F display `N/A` for null or missing values.
- The Backend's G/H/F explanation note is shown as returned.
- Truncation, empty trace, no-route and API-error states are handled.
- Search metrics are displayed from the Backend response without recomputing them in Vue.

## Tests and verification
- Vue SFC parsing and template compilation passed for both `App.vue` and `AISearchVisualization.vue` using the project's installed `@vue/compiler-sfc`.
- A full Vite production build could not be completed in this Linux validation environment because the uploaded Windows `node_modules` did not contain the Linux optional package `@rollup/rollup-linux-x64-gnu`. This is an environment/dependency packaging issue, not a reported Vue template error. Run `npm ci` on the Windows development machine and then `npm run build`.
- Backend integration tests were not run here because the uploaded ZIP did not contain the SQLite database. The existing Backend endpoint, request schema, service, and tests were inspected and used as the contract.
- Browser screenshots and live playback tests remain to be captured after running the project locally.

## Apply safely
1. Make a backup or Git commit of the current working project.
2. Extract this patch ZIP into the project root and allow it to overwrite only the two listed existing frontend files (`App.vue`, `style.css`).
3. Keep the two new frontend files at the exact paths shown above.
4. From `frontend`, run `npm ci`, then `npm run build`, then `npm run dev -- --host 0.0.0.0`.
5. Start the Backend as usual and test a route from the UI.
6. Select a route, press **Visualize AI Search**, step through the trace, and verify the old journey, simulation, and disruptions tabs still work.

## Known limitations
- The endpoint does not return geographic coordinates for all trace nodes, so this first graph is a schematic relationship graph, not a Leaflet map.
- The UI shows only states/edges recorded in the returned trace plus the final route. It does not invent unvisited network nodes.
- A full end-to-end run and screenshots still need confirmation on the user's local machine with the real database.
