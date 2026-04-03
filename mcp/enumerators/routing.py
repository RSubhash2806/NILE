import requests
import polyline

from backend.geo.osm_loader import load_graph
from backend.geo.router import compute_route
from backend.geo.cost_model import estimate_drive_time

class RoutingService:
    def __init__(self):
        # Local routing doesn't need to maintain an HTTP connection state
        pass

    def get_routes(self, situation):
        """
        Generate multiple route options for the same trip using local OSM router.
        """
        profiles = ["car"]  # Later expand to bike, foot etc.
        routes = []

        try:
            # We use a 5000m radius for quick local routing during test execution
            G = load_graph(situation.start_lat, situation.start_lng, radius_m=10000)

            for profile in profiles:
                # Local router only supports 'car' profile effectively right now
                route_data = compute_route(G, situation.start_lat, situation.start_lng, situation.end_lat, situation.end_lng)
                
                if route_data:
                    distance_km = route_data["distance_km"]
                    time_minutes = estimate_drive_time(distance_km)
                    
                    # Convert node IDs back to coordinates for polyline encoding
                    node_coords = [(G.nodes[n]['y'], G.nodes[n]['x']) for n in route_data["route_nodes"]]
                    encoded_poly = polyline.encode(node_coords)
                    
                    processed = {
                        "profile": profile,
                        "distance_km": round(distance_km, 2),
                        "time_minutes": round(time_minutes, 2),
                        "raw_time_ms": int(time_minutes * 60000),
                        "raw_distance_m": int(distance_km * 1000),
                        "geometry": encoded_poly,
                        "instructions": [],
                        "cost_estimate": self._estimate_cost(distance_km),
                        "stress_estimate": self._estimate_stress(profile, distance_km),
                        "risk_estimate": self._estimate_risk(profile)
                    }
                    routes.append(processed)
        except Exception as e:
            print(f"Routing failed: {e}")

        return routes

    def _estimate_cost(self, distance_km):
        # simple heuristic: ₹12 per km
        return round(distance_km * 12, 2)

    def _estimate_stress(self, profile, distance_km):
        base = 0.5
        if profile == "car":
            base += 0.2
        return round(base + (distance_km / 50), 2)

    def _estimate_risk(self, profile):
        if profile == "car":
            return 0.4
        return 0.2
