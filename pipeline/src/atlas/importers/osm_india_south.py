"""Today's Vijayanagara and the towns around it from OpenStreetMap (osm.py reads it). Geofabrik cuts India into zones, and Hampi lies in the southern one."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-india-south-2026"
FILE = "southern-zone-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/india/southern-zone/{FILE}", "28fc4b5e4f569f50ac9dc45a98abaff5")]
