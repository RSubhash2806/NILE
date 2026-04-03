# backend/vendors/foursquare_ingest.py

import requests
import psycopg2
import traceback

print("Script started")

try:
    API_KEY = "fsq3N+i4stwG0ObfJHFz9mR3cKVBFwO+sfQZtvRDrlnpzvI="

    CENTER_LAT = 12.9081
    CENTER_LON = 77.5180
    RADIUS_M   = 5000

    CATEGORIES = {
        "13065": "restaurant",
        "13032": "cafe",
        "13145": "fast_food",
        "17069": "pharmacy",
        "11044": "bank",
        "17141": "atm",
        "11134": "fuel",
        "17035": "hospital",
        "11245": "supermarket",
        "11120": "clothes",
        "11232": "electronics",
        "13064": "bakery",
    }

    print("Connecting to database...")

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

    for fsq_category_id, nile_category in CATEGORIES.items():

        print(f"Fetching: {nile_category}...")

        url = "https://places-api.foursquare.com/places/search"

        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Accept": "application/json"
        }

        params = {
            "ll": f"{CENTER_LAT},{CENTER_LON}",
            "radius": RADIUS_M,
            "categories": fsq_category_id,
            "limit": 50,
            "fields": "name,geocodes,categories"
        }

        response = requests.get(url, headers=headers, params=params)

        print(f"  HTTP status: {response.status_code}")

        if response.status_code != 200:
            print(f"  Response: {response.text}")
            continue

        results = response.json().get("results", [])
        print(f"  Found: {len(results)}")

        for place in results:

            name = place.get("name")
            geocodes = place.get("geocodes", {}).get("main", {})
            lat = geocodes.get("latitude")
            lon = geocodes.get("longitude")

            if not lat or not lon:
                continue

            cur.execute(
                """
                INSERT INTO vendors (name, category, lat, lon, geom, source)
                VALUES (%s, %s, %s, %s,
                ST_SetSRID(ST_MakePoint(%s,%s),4326)::geography,
                'foursquare')
                """,
                (name, nile_category, lat, lon, lon, lat)
            )

            inserted += 1

    conn.commit()
    print(f"\nTotal inserted: {inserted}")

except Exception as e:
    print(f"ERROR: {e}")
    traceback.print_exc()
