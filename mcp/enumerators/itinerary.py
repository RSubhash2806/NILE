PROFILE_TO_MODE = {
    "car":        {"mode": "Car",      "cost_per_km": 12,  "stress": 0.4, "risk": 0.4},
    "bike":       {"mode": "Bike",     "cost_per_km": 2,   "stress": 0.3, "risk": 0.3},
    "foot":       {"mode": "Walking",  "cost_per_km": 0,   "stress": 0.1, "risk": 0.1},
    "motorcycle": {"mode": "Bike",     "cost_per_km": 3,   "stress": 0.3, "risk": 0.3},
    "scooter":    {"mode": "Scooter",  "cost_per_km": 3,   "stress": 0.3, "risk": 0.3},
}

DEFAULT_MODE = {"mode": "Car", "cost_per_km": 12, "stress": 0.4, "risk": 0.4}


class ItineraryService:

    def compose(self, routes, modes):
        """
        Each route gets exactly ONE mode derived from its profile.
        No cartesian product. No fictional mode labels.
        """
        actions = []

        for route in routes:
            profile = route.get("profile", "car")
            mode_meta = PROFILE_TO_MODE.get(profile, DEFAULT_MODE)

            distance_km = route.get("distance_km", 0)
            cost = round(distance_km * mode_meta["cost_per_km"], 2)

            actions.append({
                "name": f"{mode_meta['mode']} — {distance_km:.1f} km",
                "mode": mode_meta["mode"],
                "distance_km": distance_km,
                "duration_minutes": route.get("time_minutes"),
                "cost": cost,
                "stress": mode_meta["stress"],
                "risk": mode_meta["risk"],
                "geometry": route.get("geometry"),
                "instructions": route.get("instructions"),
            })

        return actions
