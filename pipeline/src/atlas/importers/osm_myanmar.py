"""Today's Mandalay from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-myanmar-2026"
FILE = "myanmar-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/myanmar/{FILE}", "23a6aef5cb78e20b6806d375719f3354")]
