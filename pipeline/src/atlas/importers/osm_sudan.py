"""Today's Meroë, with the rest of Sudan, from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-sudan-2026"
FILE = "sudan-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/africa/sudan/{FILE}", "1b23e59d72025346e454679ffc5c0141")]
