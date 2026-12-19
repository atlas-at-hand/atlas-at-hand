"""Today's New Orleans from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-louisiana-2026"
FILE = "louisiana-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/north-america/us/louisiana/{FILE}", "bd2831c3426e2083c8673ad824e9203a")]
