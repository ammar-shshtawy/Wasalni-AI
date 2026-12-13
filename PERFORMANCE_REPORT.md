# AI Search Visualization – Playback Optimization

## Inspected bottleneck
The prior playback used a 900ms interval and advanced exactly one event per tick, so selecting 4x only reduced the delay to 225ms/event. In addition, the `expanded` and `rejected` computed properties repeatedly scanned `trace.slice(0, index + 1)` on every step. With N events this caused cumulative O(N²) trace work during playback. The graph itself was already derived separately from the current index, but the SVG remained a one-time full graph render.

## Changes
- Replaced per-frame prefix scans with incremental `Set` state. Newly reached events update only the affected station state.
- Kept the original `trace` array untouched and in original order. Batch playback processes every event sequentially; it batches only Vue's visible commit.
- Added 1x, 2x, 4x, 8x, 16x and Instant modes.
- Implemented batch sizes of 1, 2, 4, 8 and 16 events per 900ms visual commit. This gives the selected multiplier as event throughput while keeping visual commits bounded to about 1.1 per second.
- Added Skip to End and Fast Forward (temporary 16x).
- Previous/Restart rebuild state only on explicit user navigation; normal playback never rescans the trace.
- Graph construction remains independent of the playback index and is not rebuilt on each playback tick.
- No backend files, algorithms, response fields, database, or API contracts changed.

## Playback schedule (scheduler-derived, not browser benchmark)
With a 900ms commit cadence, nominal event processing durations are:

| Trace events | 1x | 2x | 4x | 8x | 16x | Instant |
|---:|---:|---:|---:|---:|---:|---:|
| 500 | 450.0s | 225.0s | 112.5s | 56.25s | 28.125s | immediate |
| 1,000 | 900.0s | 450.0s | 225.0s | 112.5s | 56.25s | immediate |
| 5,000 | 4,500.0s | 2,250.0s | 1,125.0s | 562.5s | 281.25s | immediate |

These are expected scheduler durations excluding browser paint and event-loop delays. No real browser timing benchmark can be claimed from the supplied ZIP/runtime: its bundled Windows-only Rollup optional dependency cannot run in this Linux environment (`@rollup/rollup-linux-x64-gnu` missing). Run `npm ci && npm run build` on the user's Windows project, then measure actual elapsed time in the browser.

## Validation status
- Source inspection: completed.
- Backend untouched: verified by patch contents.
- Real browser responsiveness and 500/1,000/5,000-event elapsed times: not measured here.
- Full Vite production build: blocked by the source ZIP containing Windows node_modules without the Linux Rollup binary. This is an environment/package-platform issue, not a confirmed source build failure.

## Integration
Replace only `frontend/src/AISearchVisualization.vue` with the file in this patch. No App.vue, CSS, backend, or dependency changes are required for these controls because the current visualization component already contains the required control layout and classes.
