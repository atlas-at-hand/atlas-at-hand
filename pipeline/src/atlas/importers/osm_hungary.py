"""Today's Budapest from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-hungary-2026"
FILE = "hungary-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/hungary/{FILE}", "3ab395cd43f023975b42d33f32a5b333")]
