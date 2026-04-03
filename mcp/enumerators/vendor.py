# backend/mcp/enumerators/vendor.py

from backend.routing.geometry.route_corridor import RouteCorridorService

# Task keyword → list of vendor categories to search
TASK_CATEGORY_MAP = {
    # food
    "breakfast":    ["restaurant", "cafe", "bakery", "fast_food"],
    "lunch":        ["restaurant", "cafe", "fast_food"],
    "dinner":       ["restaurant", "cafe"],
    "food":         ["restaurant", "cafe", "fast_food", "bakery"],
    "eat":          ["restaurant", "cafe", "fast_food"],
    "coffee":       ["cafe", "restaurant"],
    "snack":        ["bakery", "cafe", "fast_food"],

    # health
    "mask":         ["pharmacy", "supermarket", "convenience"],
    "medicine":     ["pharmacy"],
    "medical":      ["pharmacy", "hospital", "doctors"],
    "pharmacy":     ["pharmacy"],
    "doctor":       ["doctors", "hospital"],
    "hospital":     ["hospital"],

    # shopping
    "clothes":      ["clothes"],
    "shirt":        ["clothes"],
    "shopping":     ["clothes", "supermarket", "electronics"],
    "groceries":    ["supermarket", "convenience"],
    "grocery":      ["supermarket", "convenience"],
    "electronics":  ["electronics", "mobile_phone"],
    "mobile":       ["mobile_phone", "electronics"],
    "phone":        ["mobile_phone", "electronics"],

    # transport
    "fuel":         ["fuel"],
    "petrol":       ["fuel"],
    "cash":         ["atm", "bank"],
    "atm":          ["atm"],
    "bank":         ["bank"],
}


def resolve_categories(task_name: str, task_category: str) -> list[str]:
    """
    Resolve task name + category into a list of vendor categories to search.
    Task name takes priority over task category for smart mapping.
    """
    name_lower = task_name.lower()

    for keyword, categories in TASK_CATEGORY_MAP.items():
        if keyword in name_lower:
            return categories

    return [task_category]


class VendorService:
    """
    PURE ENUMERATOR.
    Lists vendors along A → B.
    No timing, no scoring, no intelligence.
    """

    def __init__(self, vendor_store=None):
        self.store = vendor_store
        self.corridor_service = RouteCorridorService()

    def attach_vendor_data(self, action, situation):
        action["vendors"] = {}

        if not getattr(situation, "tasks", None):
            return action

        if self.store is None:
            for task in situation.tasks:
                action["vendors"][task.name] = []
            return action

        route_geometry = action["geometry"]
        route_line_wkt = self._route_line_wkt(route_geometry)


        for task in situation.tasks:
            categories = resolve_categories(task.name, task.category)

            all_vendors = []

            for category in categories:
                vendors = self.store.find_vendors_in_corridor(
                    corridor_wkt=None,
                    route_line_wkt=route_line_wkt,
                    category=category,
                    budget=task.budget,
                    limit=20,
                )
                all_vendors.extend(vendors)

            # Sort by distance, remove duplicates by id
            seen          = set()
            unique_vendors = []
            for v in sorted(all_vendors, key=lambda x: x["distance_from_route"]):
                if v["id"] not in seen:
                    seen.add(v["id"])
                    unique_vendors.append(v)

            action["vendors"][task.name] = unique_vendors[:20]

        return action

    def _route_line_wkt(self, encoded_polyline: str) -> str:
        points = self.corridor_service.decode_polyline(encoded_polyline)
        coords = [(lon, lat) for lat, lon in points]
        from shapely.geometry import LineString
        return LineString(coords).wkt
