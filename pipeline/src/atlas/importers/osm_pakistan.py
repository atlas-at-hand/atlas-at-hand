"""Today's Lahore from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-pakistan-2026"
FILE = "pakistan-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/pakistan/{FILE}", "c47341d4b6d6c02311e17b2e81495e89")]
