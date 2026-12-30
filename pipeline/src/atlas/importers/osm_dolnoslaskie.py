"""Today's Lower Silesia from OpenStreetMap (osm.py reads it), for the ground of a battle."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-dolnoslaskie-2026"
FILE = "dolnoslaskie-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/poland/dolnoslaskie/{FILE}", "009d33bb358eabd0e01fc4ab5158ccc9")]
