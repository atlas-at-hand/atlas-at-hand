"""Today's Beijing from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-beijing-2026"
FILE = "beijing-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/china/beijing/{FILE}", "9870904babea90c6086b2d8b578da02e")]
