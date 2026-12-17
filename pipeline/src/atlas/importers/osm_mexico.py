"""Today's Mexico City from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-mexico-2026"
FILE = "mexico-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/north-america/mexico/{FILE}", "b78aa5d389dce01543e65b60a0560377")]
