"""Today's Bulgaria from OpenStreetMap (osm.py reads it), for the ground of a battle."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-bulgaria-2026"
FILE = "bulgaria-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/bulgaria/{FILE}", "4c4a52210883e5ad711cff8caa537f70")]
