"""Today's Herat from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-afghanistan-2026"
FILE = "afghanistan-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/afghanistan/{FILE}", "772406eb6a143e37287afdfde7ed5e4c")]
