"""Today's Dublin from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-ireland-2026"
FILE = "ireland-and-northern-ireland-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/ireland-and-northern-ireland/{FILE}", "aad2b700b9e2a88279dc5ae83f555fcb")]
