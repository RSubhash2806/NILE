# backend/vendors/models.py

from dataclasses import dataclass


@dataclass
class VendorCandidate:
    id: int
    name: str
    category: str
    price_min: int | None
    price_max: int | None
    distance_from_route_m: float
