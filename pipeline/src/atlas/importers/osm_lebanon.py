"""Today's Tyre from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-lebanon-2026"
FILE = "lebanon-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/lebanon/{FILE}", "df6d6b4fd9089121caf06e2447ef5f50")]
