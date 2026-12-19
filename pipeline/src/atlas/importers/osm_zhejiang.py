"""Today's Hangzhou from OpenStreetMap, in the extract of the province of Zhejiang (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-zhejiang-2026"
FILE = "zhejiang-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/china/zhejiang/{FILE}", "5ac0ecc4d85ca652aa1ca379a6e87e2b")]
