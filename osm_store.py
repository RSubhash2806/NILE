# backend/vendors/osm_store.py

from sqlalchemy import text


class OSMVendorStore:
    def __init__(self, db_session):
        self.db = db_session

    def find_vendors_in_corridor(
        self,
        corridor_wkt: str,
        route_line_wkt: str,
        category: str,
        budget: int | None,
        limit: int = 50,
    ):
        query = text("""
            SELECT
                v.id,
                v.name,
                v.category,
                v.avg_cost,
                v.rating,
                ST_Distance(
                    v.geom::geography,
                    ST_SetSRID(
                        ST_GeomFromText(:route_line),
                        4326
                    )::geography
                ) AS distance_from_route,
                ST_LineLocatePoint(
                    ST_SetSRID(
                        ST_GeomFromText(:route_line),
                        4326
                    ),
                    v.geom::geometry
                ) AS route_fraction
            FROM vendors v
            WHERE
                v.category = :category
                AND ST_DWithin(
                    v.geom::geography,
                    ST_SetSRID(
                        ST_GeomFromText(:route_line),
                        4326
                    )::geography,
                    :corridor_radius
                )
                AND (
                    :budget IS NULL
                    OR v.avg_cost IS NULL
                    OR v.avg_cost <= :budget
                )
            ORDER BY distance_from_route
            LIMIT :limit;
        """)

        rows = self.db.execute(
            query,
            {
                "route_line":     route_line_wkt,
                "category":       category,
                "budget":         budget,
                "corridor_radius": 800,
                "limit":          limit,
            }
        ).mappings().all()


        results = []
        for r in rows:
            results.append({
                "id":                   r["id"],
                "name":                 r["name"] if r["name"] else r["category"],
                "category":             r["category"],
                "avg_cost":             r["avg_cost"],
                "rating":               r["rating"],
                "distance_from_route":  float(r["distance_from_route"]),
                "route_fraction":       float(r["route_fraction"])
                                        if r["route_fraction"] is not None
                                        else 0.5,
            })

        return results
