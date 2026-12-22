"""Today's Miami, with the rest of Florida, from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-florida-2026"
FILE = "florida-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/north-america/us/florida/{FILE}", "930182df33123f8a5019d3424f4c59f4")]
