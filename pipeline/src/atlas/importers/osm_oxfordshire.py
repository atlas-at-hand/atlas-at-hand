"""Today's Oxford and its county from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-oxfordshire-2026"
FILE = "oxfordshire-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/united-kingdom/england/oxfordshire/{FILE}", "eb78baea67a22344f1395f5eca4731f7")]
