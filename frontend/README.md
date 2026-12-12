# Wasalni AI — Frontend

Arabic Vue 3 interface using Vite and Leaflet. It supports station search, map selection, route preferences, budget, alternatives, fare details, algorithm comparison, disruption simulation and manual journey progress.

## Development

Start the backend from the project root as described in the root README. In a separate terminal:

```sh
cd frontend
npm ci
npm run dev
```

Open http://127.0.0.1:5173. The development server proxies `/api` and `/health` to port 8000. Node.js 20+ is recommended.

## Production build

```sh
npm ci
npm run build
```

Run these commands from `frontend`. Serve `dist` through the web server. Leave `VITE_API_BASE` unset for same-origin deployment and proxy `/api/` and `/health` to the backend without rewriting paths. If using a separate API origin, configure the build-time `VITE_API_BASE` and backend CORS accordingly. Use HTTPS for browser geolocation. See the root README for deployment and access-control notes.

## Acceptance checks

- Load stations and lines; select two distinct stations by search or map.
- Try all route objectives, long journeys, custom weights, sufficient and insufficient budgets.
- Switch alternatives and check geometry, fare breakdown and instructions.
- Compare algorithms and simulate a delay or closure.
- Test saved disruptions and replanning on a backup/test database.
- Check mobile layout, GPS permissions and manual trip progress.

The owner has tested the site locally. Repeat the production build and browser checks on the deployment target. The fixed search expansion cutoff has been removed, but multi-criteria and budget recommendations remain approximate. Coverage is Greater Cairo; map geometry, road fares and waits are estimates. There is no live tracking. Online map tiles require internet access.
