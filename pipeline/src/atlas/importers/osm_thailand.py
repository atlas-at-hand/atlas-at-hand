"""Today's Bangkok, with the rest of Thailand, from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-thailand-2026"
FILE = "thailand-260101.osm.pbf"
# Geofabrik's server timed out on the checksum file while this was fetched, in parts, so the md5 is not verified.
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/thailand/{FILE}", None)]
