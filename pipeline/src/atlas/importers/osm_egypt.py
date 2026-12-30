"""Today's Cairo, Memphis, Amarna, Abydos and Luxor from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-egypt-2026"
FILE = "egypt-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/africa/egypt/{FILE}", "4550e5053ab17c98a36c721f384905e3")]
