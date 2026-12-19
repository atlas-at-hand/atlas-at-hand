"""Today's Kyiv from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-ukraine-2026"
FILE = "ukraine-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/{FILE}", "4a0ec0389769145450b5093eaeb9fc1b")]
