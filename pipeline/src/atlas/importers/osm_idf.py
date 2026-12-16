"""Today's Paris from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-ile-de-france-2026"
FILE = "ile-de-france-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/france/{FILE}", "eece6bc5629942cd0813391a8f607f9c")]
