"""Today's water of the province of Anhui from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-anhui-2026"
FILE = "anhui-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/china/anhui/{FILE}", "f349fe155e522b3d516affe2f309e5ce")]
