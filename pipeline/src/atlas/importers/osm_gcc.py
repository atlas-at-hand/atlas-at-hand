"""Today's coast of Kuwait from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-gcc-states-2026"
FILE = "gcc-states-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/gcc-states/{FILE}", "318d2a0f104f95c2311bc040e6d12bae")]
