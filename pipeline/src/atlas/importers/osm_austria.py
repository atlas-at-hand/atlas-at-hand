"""Today's Vienna from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-austria-2026"
FILE = "austria-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/austria/{FILE}", "d3c3eb51301ee9cf82ec15f88857e0d3")]
