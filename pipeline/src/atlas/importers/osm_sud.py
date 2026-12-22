"""Today's Naples and Pompeii from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-sud-2026"
FILE = "sud-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/italy/sud/{FILE}", "687835185823b505585fcd79a57158b8")]
