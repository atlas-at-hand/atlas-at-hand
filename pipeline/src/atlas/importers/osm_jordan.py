"""Today's Petra and Wadi Musa from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-jordan-2026"
FILE = "jordan-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/jordan/{FILE}", "f49f2906e9835c9bc87fe8d56667be39")]
