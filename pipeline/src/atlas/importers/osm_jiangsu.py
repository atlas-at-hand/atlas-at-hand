"""Today's Nanjing from OpenStreetMap, in the extract of the province of Jiangsu (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-jiangsu-2026"
FILE = "jiangsu-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/china/jiangsu/{FILE}", "f67e2502cb80944489d1d50e3c6ed6a7")]
