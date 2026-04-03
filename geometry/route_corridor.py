from shapely.geometry import LineString, Polygon
from shapely.ops import transform
from pyproj import Transformer
import polyline
from typing import List, Tuple

LatLng = Tuple[float, float]


class RouteCorridorService:
    """
    Builds a spatial corridor polygon around a route.

    Responsibility:
    - Decode GraphHopper polyline
    - Construct a metric buffer corridor
    - Return WGS84 polygon usable by PostGIS
    """

    def __init__(self):
        # WGS84 (lat/lon) → Web Mercator (meters)
        self._to_meters = Transformer.from_crs(
            "EPSG:4326",
            "EPSG:3857",
            always_xy=True
        ).transform

        # Web Mercator → WGS84
        self._to_latlng = Transformer.from_crs(
            "EPSG:3857",
            "EPSG:4326",
            always_xy=True
        ).transform

    def decode_polyline(self, encoded_polyline: str) -> List[LatLng]:
        """
        Decode GraphHopper encoded polyline into (lat, lon) points.
        """
        return polyline.decode(encoded_polyline)

    def build_corridor_from_points(
        self,
        latlng_points: List[LatLng],
        corridor_width_m: float = 800
    ) -> Polygon:
        """
        Build a buffered corridor polygon from route points.
        """

        if not latlng_points or len(latlng_points) < 2:
            raise ValueError("Route must contain at least 2 points")

        # Convert (lat, lon) → (lon, lat) for Shapely
        line = LineString(
            [(lon, lat) for lat, lon in latlng_points]
        )

        # Project to meters
        line_m = transform(self._to_meters, line)

        # Buffer in meters
        corridor_m = line_m.buffer(
            corridor_width_m,
            cap_style=2,   # flat ends
            join_style=2   # miter joins
        )

        # Back to WGS84
        return transform(self._to_latlng, corridor_m)

    def build_corridor_from_encoded_polyline(
        self,
        encoded_polyline: str,
        corridor_width_m: float = 800
    ) -> Polygon:
        """
        Convenience wrapper: polyline → corridor polygon.
        """
        points = self.decode_polyline(encoded_polyline)
        return self.build_corridor_from_points(points, corridor_width_m)
