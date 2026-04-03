from pyrosm import OSM
import psycopg2

PBF_PATH = "routing/graphhopper/karnataka-latest.osm.pbf"

conn = psycopg2.connect(
    dbname="nile",
    user="postgres",
    password="niledatabase",
    host="localhost",
    port="5432"
)

cur = conn.cursor()

print("Loading OSM dataset...")
osm = OSM(PBF_PATH)

# Extract POIs
pois = osm.get_pois()

# Categories we want
ALLOWED = {
    "restaurant",
    "cafe",
    "fast_food",
    "pharmacy",
    "bank",
    "fuel",
    "hospital",
    "supermarket",
    "clothes",
    "bakery"
}

count = 0

for _, row in pois.iterrows():

    category = None

    if row.get("amenity") in ALLOWED:
        category = row["amenity"]

    if row.get("shop") in ALLOWED:
        category = row["shop"]

    if not category:
        continue

    name = row.get("name")
    lat = row.geometry.y
    lon = row.geometry.x

    cur.execute(
        """
        INSERT INTO vendors (name, category, lat, lon, geom)
        VALUES (%s,%s,%s,%s,
        ST_SetSRID(ST_MakePoint(%s,%s),4326)::geography)
        """,
        (name, category, lat, lon, lon, lat)
    )

    count += 1

    if count % 1000 == 0:
        print("Inserted", count)

conn.commit()

print("Finished ingestion:", count)