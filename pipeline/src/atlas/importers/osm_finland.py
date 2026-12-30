"""Today's coast and lakes of Finland from OpenStreetMap (osm.py reads it), for the shores of Ostrobothnia."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-finland-2026"
FILE = "finland-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/{FILE}", "349396cf757484f3f1f9fad60a7f0630")]
