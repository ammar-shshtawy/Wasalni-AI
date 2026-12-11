from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from app.services.disruption_service import (
    create_disruption, deactivate_disruption, replan_route
)

router = APIRouter(prefix="/disruptions", tags=["Disruptions"])


class DisruptionRequest(BaseModel):
    connection_id: int
    disruption_type: str = Field(min_length=1)
    extra_delay: float = Field(default=0, ge=0)
    is_blocked: bool = False


from app.schemas.route import RouteRequest as ReplanRequest
from app.services.route_service import find_route


@router.post("/")
def add_disruption(request: DisruptionRequest):
    try:
        disruption_id = create_disruption(
            request.connection_id,
            request.disruption_type,
            request.extra_delay,
            request.is_blocked,
        )
        return {"disruption_id": disruption_id, "status": "active"}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{disruption_id}/deactivate")
def remove_disruption(disruption_id: int):
    if not deactivate_disruption(disruption_id):
        raise HTTPException(status_code=404, detail="Disruption not found")
    return {"status": "inactive", "disruption_id": disruption_id}


@router.post("/replan")
def replan(request: ReplanRequest):
    try:
        result = find_route(request.start, request.goal, request.objective, request.weights, request.budget)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if result is None:
        raise HTTPException(status_code=404, detail="No alternative route found")
    return result

@router.get('/')
def list_disruptions():
    from contextlib import closing
    from app.core.database import get_connection
    with closing(get_connection()) as db:
        return [dict(r) for r in db.execute('SELECT * FROM disruptions ORDER BY disruption_id DESC')]
