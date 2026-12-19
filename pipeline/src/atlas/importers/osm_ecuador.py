"""Today's Quito from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-ecuador-2026"
FILE = "ecuador-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/south-america/ecuador/{FILE}", "0baa2cd5d8d5585b6ce2339c361a52c7")]
