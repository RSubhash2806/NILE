# backend/engine/tasks.py

from dataclasses import dataclass
from typing import Optional


@dataclass
class Task:
    name: str                 # "food", "shopping", "health"
    category: str             # "restaurant", "clothing", "pharmacy"
    budget: Optional[int]     # per-task budget
