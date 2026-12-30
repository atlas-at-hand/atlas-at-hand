"""Today's coast and lakes of Kachchh from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-india-west-2026"
FILE = "western-zone-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/india/western-zone/{FILE}", "d62746c49b4ba9277e1e6de4b5afad70")]
