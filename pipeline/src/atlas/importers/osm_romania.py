"""Today's coast and delta of Romania from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-romania-2026"
FILE = "romania-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/romania/{FILE}", "c8ebd7b2bd45ac211d05e67f7ba9e862")]
