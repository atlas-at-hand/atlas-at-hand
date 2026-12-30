"""Today's Picardy from OpenStreetMap (osm.py reads it), for the ground of a battle."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-picardie-2026"
FILE = "picardie-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/france/picardie/{FILE}", "f173006183d23b7f479b08cb9fb7a88d")]
