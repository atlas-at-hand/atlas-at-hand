"""Today's Stockholm from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-sweden-2026"
FILE = "sweden-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/sweden/{FILE}", "b75ebc0591448eb83be35f46c53ce0e7")]
