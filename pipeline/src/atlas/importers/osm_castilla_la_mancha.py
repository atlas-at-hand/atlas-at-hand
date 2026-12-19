"""Today's Toledo from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-castilla-la-mancha-2026"
FILE = "castilla-la-mancha-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/spain/castilla-la-mancha/{FILE}", "943e7e46e4867c5b98b747c14280311c")]
