"""Today's Hanoi and Huế, with the rest of Vietnam, from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-vietnam-2026"
FILE = "vietnam-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/vietnam/{FILE}", "34f05f7b922e166ef2774a091310179e")]
