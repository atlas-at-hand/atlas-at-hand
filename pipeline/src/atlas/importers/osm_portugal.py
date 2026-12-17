"""Today's Lisbon from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-portugal-2026"
FILE = "portugal-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/portugal/{FILE}", "ee2b36a402041ed7054541066bfcdd28")]
