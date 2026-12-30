"""Today's Aral Sea from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-kazakhstan-2026"
FILE = "kazakhstan-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/kazakhstan/{FILE}", "7a3b1f56bddc8101453a765ef9e07daf")]
