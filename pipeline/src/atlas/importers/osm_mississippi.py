"""Today's coast of the state of Mississippi from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-mississippi-2026"
FILE = "mississippi-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/north-america/us/mississippi/{FILE}", "9007dae989544a6d751a126a80b1a54d")]
