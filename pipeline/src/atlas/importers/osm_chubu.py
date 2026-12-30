"""Today's Chūbu in Japan from OpenStreetMap (osm.py reads it), for the ground of a battle."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-chubu-2026"
FILE = "chubu-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/japan/chubu/{FILE}", "90de79b8daa27ddd7f311c2ca4ecc6b2")]
