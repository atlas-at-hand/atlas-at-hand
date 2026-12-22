"""Today's Merv from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-turkmenistan-2026"
FILE = "turkmenistan-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/turkmenistan/{FILE}", "10e5d7d2e0d6785ae79cb0ebf72e0fab")]
