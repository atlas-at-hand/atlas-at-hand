"""Today's Tunis and Carthage from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-tunisia-2026"
FILE = "tunisia-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/africa/tunisia/{FILE}", "2a736fe70814f260853a835d75941f31")]
