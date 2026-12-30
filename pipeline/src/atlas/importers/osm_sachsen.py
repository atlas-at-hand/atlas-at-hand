"""Today's Saxony from OpenStreetMap (osm.py reads it), for the ground of a battle."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-sachsen-2026"
FILE = "sachsen-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/germany/{FILE}", "d8c8a9bb8820d13bb7bd6c80c6ef687a")]
