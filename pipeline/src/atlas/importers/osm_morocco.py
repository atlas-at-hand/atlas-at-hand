"""Today's Fez from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-morocco-2026"
FILE = "morocco-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/africa/morocco/{FILE}", "37ff8bcbf9e728accaa85bca5e40a85d")]
