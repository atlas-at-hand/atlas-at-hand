"""Today's Shanghai from OpenStreetMap, in the extract of the municipality (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-shanghai-2026"
FILE = "shanghai-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/china/shanghai/{FILE}", "db5222c93e268486c6c857ed04bd6437")]
