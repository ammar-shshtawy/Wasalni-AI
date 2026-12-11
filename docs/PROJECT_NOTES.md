# Project structure and final checks

- `backend/app/algorithms`: A*, UCS and Greedy comparison implementations.
- `backend/app/routing`: route planner, cost, fare and budget logic.
- `backend/app/graph`: transportation graph and builder.
- `backend/app/api`: HTTP endpoints for network, routes and disruptions.
- `backend/app/core/database.py`: SQLite access and schema.
- `frontend/src`: Arabic interface, map, route selection and manual trip progress.
- `backend/tests`: automated tests.

Empty `__init__.py` files are intentional Python package markers. Empty `config.py`, `schemas/disruption.py` and `services/graph_service.py` are reserved modules; no direct imports were found in the inspected backend. They are retained to avoid breaking external imports. `.gitkeep` files in otherwise empty directories are intentional.

## Manual acceptance checklist
- Start both servers and verify areas and station suggestions.
- Try short and long journeys, all objectives and budget constraints.
- Switch alternatives and verify map and instructions update together.
- Check GPS permission granted and denied, and outside coverage.
- Check transport icons, Arabic names and walking instructions.
- Complete and cancel trip progress; check arrival message.
- Compare algorithms and simulate delay/closure using a backup database.
- Check mobile layout and production build.

No live traffic or vehicle location is claimed. Do not publish GTFS or database files until redistribution rights are confirmed.
