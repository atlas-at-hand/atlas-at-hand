"""Today's Tokyo from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-kanto-2026"
FILE = "kanto-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/japan/kanto/{FILE}", "43de89c68af54ea9d1206afaa1ff0b1a")]
