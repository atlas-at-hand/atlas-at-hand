"""Today's Aksum, with the rest of Ethiopia, from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-ethiopia-2026"
FILE = "ethiopia-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/africa/ethiopia/{FILE}", "4acf9e1dc849ca700a96c1b9811f18bd")]
