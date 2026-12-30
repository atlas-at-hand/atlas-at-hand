"""Today's Lorraine from OpenStreetMap (osm.py reads it), for the ground of a battle."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-lorraine-2026"
FILE = "lorraine-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/france/lorraine/{FILE}", "ec9893f791389903fbb534b8c793513e")]
