# backend/vendors/overpass_ingest.py

import requests
import psycopg2
import traceback

print("Script started")

try:
    OVERPASS_URL = "https://overpass-api.de/api/interpreter"

    # Center: JSSATE, 5km radius
    CENTER_LAT = 12.9081
    CENTER_LON = 77.5180
    RADIUS_M   = 5000

    query = f"""
    [out:json][timeout:60];
    (
      node["amenity"="restaurant"](around:{RADIUS_M},{CENTER_LAT},{CENTER_LON});
      node["amenity"="cafe"](around:{RADIUS_M},{CENTER_LAT},{CENTER_LON});
      node["amenity"="fast_food"](around:{RADIUS_M},{CENTER_LAT},{CENTER_LON});
      node["amenity"="pharmacy"](around:{RADIUS_M},{CENTER_LAT},{CENTER_LON});
      node["amenity"="bank"](around:{RADIUS_M},{CENTER_LAT},{CENTER_LON});
      node["amenity"="atm"](around:{RADIUS_M},{CENTER_LAT},{CENTER_LON});
      node["amenity"="fuel"](around:{RADIUS_M},{CENTER_LAT},{CENTER_LON});
      node["amenity"="hospital"](around:{RADIUS_M},{CENTER_LAT},{CENTER_LON});
      node["amenity"="doctors"](around:{RADIUS_M},{CENTER_LAT},{CENTER_LON});
      node["shop"="supermarket"](around:{RADIUS_M},{CENTER_LAT},{CENTER_LON});
      node["shop"="clothes"](around:{RADIUS_M},{CENTER_LAT},{CENTER_LON});
      node["shop"="electronics"](around:{RADIUS_M},{CENTER_LAT},{CENTER_LON});
      node["shop"="bakery"](around:{RADIUS_M},{CENTER_LAT},{CENTER_LON});
      node["shop"="mobile_phone"](around:{RADIUS_M},{CENTER_LAT},{CENTER_LON});
      node["shop"="grocery"](around:{RADIUS_M},{CENTER_LAT},{CENTER_LON});
      node["shop"="convenience"](around:{RADIUS_M},{CENTER_LAT},{CENTER_LON});
    );
    out;
    """

    print("Requesting Overpass API...")
    response = requests.post(OVERPASS_URL, data=query)
    print(f"HTTP status: {response.status_code}")

    if response.status_code != 200:
        print(f"Error: {response.text}")
        exit()

    data = response.json()
    print(f"Elements returned: {len(data['elements'])}")

    conn = psycopg2.connect(
        dbname="nile",
        user="postgres",
        password="niledatabase",
        host="localhost",
        port="5432"
    )
    cur = conn.cursor()
    print("Database connected")

    inserted = 0
    skipped  = 0

    for el in data["elements"]:

        tags     = el.get("tags", {})
        name     = tags.get("name")
        lat      = el.get("lat")
        lon      = el.get("lon")

        category = (
            tags.get("amenity") or
            tags.get("shop")
        )

        if not category or not lat or not lon:
            continue

        cur.execute(
            """
            INSERT INTO vendors (name, category, lat, lon, geom, source)
            SELECT %s, %s, %s, %s,
            ST_SetSRID(ST_MakePoint(%s,%s),4326)::geography,
            %s
            WHERE NOT EXISTS (
                SELECT 1 FROM vendors v
                WHERE v.name = %s
                AND v.category = %s
                AND ST_Distance(
                    v.geom,
                    ST_SetSRID(ST_MakePoint(%s,%s),4326)::geography
                ) < 50
            )
            """,
            (name, category, lat, lon, lon, lat, 'osm_radius',
             name, category, lon, lat)
        )

        if cur.rowcount == 1:
            inserted += 1
        else:
            skipped += 1

        if inserted % 500 == 0 and inserted > 0:
            print(f"  Inserted {inserted} so far...")

    conn.commit()
    print(f"\nInserted : {inserted}")
    print(f"Skipped  : {skipped} (duplicates)")

except Exception as e:
    print(f"ERROR: {e}")
    traceback.print_exc()