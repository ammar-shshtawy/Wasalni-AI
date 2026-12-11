from typing import Optional, Literal
from pydantic import BaseModel, Field


class RouteRequest(BaseModel):
    start: int
    goal: int
    objective: Literal["fastest", "cheapest", "balanced", "minimum_transfers", "custom"] = "fastest"
    weights: Optional[dict[str, float]] = None
    budget: Optional[float] = Field(default=None, ge=0)
