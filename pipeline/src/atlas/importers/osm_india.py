"""Today's Delhi from OpenStreetMap (osm.py reads it). Geofabrik cuts India into zones, and Delhi lies in the northern one."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-india-north-2026"
FILE = "northern-zone-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/india/northern-zone/{FILE}", "05336390d75290ed15ea7a328954079e")]
