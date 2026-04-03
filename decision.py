from typing import List, Optional
from pydantic import BaseModel


class Instruction(BaseModel):
    distance: float
    time: float
    text: str
    street_name: str
    sign: int
    heading: float | None = None


class Decision(BaseModel):
    name: str
    mode: str
    distance_km: float
    duration_minutes: float
    cost: float
    stress: float
    risk: float
    geometry: str
    instructions: list[Instruction]
    vendor_rating: float


class Alternative(BaseModel):
    action: Decision
    vector: dict


class Why(BaseModel):
    budget_score: float
    stress_score: float
    risk_score: float
    bias_score: float
    intent: str


class DecisionResponse(BaseModel):
    decision: Decision
    why: Why
    alternatives: Optional[List[Alternative]] = []
