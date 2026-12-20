"""Today's Kathmandu valley, with the rest of Nepal, from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-nepal-2026"
FILE = "nepal-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/nepal/{FILE}", "2a771ff334eae3fd1ec92f0115366ecf")]
