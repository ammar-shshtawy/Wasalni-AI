from fastapi import APIRouter, HTTPException
from app.schemas.route import RouteRequest
from app.services.route_service import find_route

router = APIRouter(prefix="/routes", tags=["Routes"])


@router.post("/search")
def search_route(request: RouteRequest):
    try:
        result = find_route(request.start, request.goal, request.objective,
                            request.weights, request.budget)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if result is None:
        raise HTTPException(status_code=404, detail="No suitable route found.")
    return result

from app.services.route_service import alternatives, compare, decorate
from app.graph.builder import build_transportation_graph
from app.routing.planner import plan_route
from pydantic import Field

@router.post('/alternatives')
def alternative_routes(request: RouteRequest):
    try: return alternatives(request.start,request.goal,request.objective,request.weights,request.budget)
    except ValueError as e: raise HTTPException(400,str(e))

@router.post('/compare')
def compare_algorithms(request: RouteRequest):
    try: return compare(request.start,request.goal)
    except ValueError as e: raise HTTPException(400,str(e))

class SimulationRequest(RouteRequest):
    connection_id:int
    extra_delay:float=Field(default=0,ge=0)
    is_blocked:bool=False

@router.post('/simulate')
def simulate(request:SimulationRequest):
    graph=build_transportation_graph()
    args=(request.start,request.goal,request.objective,request.weights,request.budget)
    try:
        before=decorate(graph,plan_route(graph,*args),request.objective,request.budget)
        found=False
        for edges in graph.adjacency_list.values():
            for e in edges[:]:
                if e['connection_id']==request.connection_id:
                    found=True
                    if request.is_blocked: edges.remove(e)
                    else: e['duration']+=request.extra_delay
        if not found: raise ValueError('Connection not available')
        after=decorate(graph,plan_route(graph,*args),request.objective,request.budget)
        return {'before':before,'after':after}
    except ValueError as e: raise HTTPException(400,str(e))
