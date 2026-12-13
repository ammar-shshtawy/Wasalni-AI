from typing import Optional, Literal
from pydantic import BaseModel, Field


class SearchVisualizationRequest(BaseModel):
    start: int
    goal: int
    objective: Literal['fastest', 'cheapest', 'balanced', 'minimum_transfers', 'custom'] = 'fastest'
    weights: Optional[dict[str, float]] = None
    budget: Optional[float] = Field(default=None, ge=0)
    algorithm: Literal['state_aware_astar', 'astar', 'ucs', 'greedy'] = 'state_aware_astar'
    max_trace_events: int = Field(default=5000, ge=1, le=20000)
