"""Today's Madrid from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-madrid-2026"
FILE = "madrid-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/spain/madrid/{FILE}", "b77621c8d7c1ea2ebe5ee354fc3ed1c0")]
