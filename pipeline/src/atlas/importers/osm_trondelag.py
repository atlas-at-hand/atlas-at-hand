"""Today's waters around Verdal from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-trondelag-2026"
FILE = "trondelag-261201.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/norway/trondelag/{FILE}", "1f1dcd5ec40dcbebb827bcd9ca4099fe")]
