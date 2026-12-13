# Wasalni AI – AI Search Visualization refinement

## Changes
- Reworked the deterministic graph layout to use a near-square grid with wider horizontal and vertical spacing, rather than five fixed columns that produced a tall narrow drawing.
- Increased the graph viewport height and node/label readability.
- Added SVG viewport controls: zoom in/out, fit-to-screen, pointer drag pan, and mouse-wheel zoom. These controls only change the SVG viewBox; they do not alter search data.
- Replaced the generic backend `g_h_f_note` paragraph with frontend explanations selected strictly by the returned algorithm identifier (`result.algorithm`). G/H/F values continue to come from the current trace event and nulls display as N/A.
- Replaced the long route paragraph with a timeline built from the actual `route.stops`, `route.segments`, and `route.path` ordering. Transfer markers are inferred only where adjacent returned segments change mode or line; station names and order are taken from the response.
- Reduced the visual playback commit interval from 900ms to 120ms while preserving batch sizes 1/2/4/8/16 and sequential processing of every event. No event is removed or reordered.
- No backend files, algorithms, API schemas, database files, or existing search page logic were changed.

## Scheduler-based duration estimate (not a browser measurement)
At 120ms per visual commit and batch sizes 1/2/4/8/16, 5,000 trace events have nominal durations of:

| Speed | Events per commit | Nominal duration |
|---|---:|---:|
| 1x | 1 | 600s (10m) |
| 2x | 2 | 300s (5m) |
| 4x | 4 | 150s (2m 30s) |
| 8x | 8 | 75s (1m 15s) |
| 16x | 16 | 37.5s |
| Instant | all | one state update |

These are scheduler calculations only. Actual browser duration and frame responsiveness must be measured in the user's Windows browser with the real API trace. No browser screenshots or measured runtime are claimed because the supplied archive does not include a runnable browser session or installed platform-compatible Vite dependencies.

## Verification status
- Backend contract reviewed: request schema supports `start`, `goal`, `objective`, `weights`, `budget`, `algorithm`, and `max_trace_events`; response route decoration includes ordered `stops`, `segments`, and `path`.
- Source-level check: frontend changes are confined to the visualization component and visualization styles.
- Not verified in a live browser: graph interaction, all four algorithm responses, route timeline appearance, and actual playback timings. Run `npm ci`, `npm run build`, then test A*, State-aware A*, UCS, and Greedy against the live API before committing.
