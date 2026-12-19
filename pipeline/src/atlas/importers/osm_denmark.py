"""Today's Copenhagen from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-denmark-2026"
FILE = "denmark-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/{FILE}", "5d40976f6bc879fec2dc7ccb3a434bdb")]
