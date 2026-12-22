"""Istanbul and the other cities of Turkey today, from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-turkey-2026"
FILE = "turkey-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/turkey/{FILE}", "51a094ccce9f16962e033c323a23c461")]
