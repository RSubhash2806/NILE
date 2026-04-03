# backend/schemas/request.py

from typing import List, Optional
from pydantic import BaseModel


class TaskRequest(BaseModel):
    name: str
    category: str
    budget: Optional[int] = None


class DecideRequest(BaseModel):
    intent: str = "navigate"

    start_lat: float
    start_lng: float
    end_lat: float
    end_lng: float

    constraints: dict = {}

    tasks: List[TaskRequest] = []
