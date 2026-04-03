import requests

class RoutingProvider:

    def get_route(self, start_lat, start_lng, end_lat, end_lng):
        gh_url = "http://localhost:8989/route"

        params = {
            "point": [
                f"{start_lat},{start_lng}",
                f"{end_lat},{end_lng}"
            ],
            "profile": "car",
            "locale": "en",
            "instructions": "true",
            "points_encoded": "true"
        }

        response = requests.get(gh_url, params=params).json()

        path = response["paths"][0]

        return {
            "type": "drive",
            "distance_km": path["distance"] / 1000,
            "time_minutes": path["time"] / 60000,
            "instructions": path["instructions"],
            "raw": path
        }
