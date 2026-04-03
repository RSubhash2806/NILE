-- backend/infra/db/migrations/001_create_osm_vendors.sql

CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE IF NOT EXISTS osm_vendors (
    id BIGSERIAL PRIMARY KEY,

    osm_id BIGINT,
    name TEXT,

    category TEXT NOT NULL,
    subcategory TEXT,

    price_min INTEGER,
    price_max INTEGER,

    geom GEOGRAPHY(Point, 4326),

    source TEXT DEFAULT 'osm',
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_osm_vendors_geom
ON osm_vendors
USING GIST (geom);

CREATE INDEX IF NOT EXISTS idx_osm_vendors_category
ON osm_vendors (category);
