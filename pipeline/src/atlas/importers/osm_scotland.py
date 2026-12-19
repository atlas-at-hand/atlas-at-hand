"""Today's Edinburgh from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-scotland-2026"
FILE = "scotland-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/united-kingdom/scotland/{FILE}", "3c563e0d505c2df3d9eaf71e56f8259b")]
