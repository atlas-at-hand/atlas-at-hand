"""Today's shore, lakes and rivers of the Ganges delta in West Bengal, from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-india-east-2026"
FILE = "eastern-zone-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/india/eastern-zone/{FILE}", "66b664bcbe6e59ac6c158720f0048649")]
