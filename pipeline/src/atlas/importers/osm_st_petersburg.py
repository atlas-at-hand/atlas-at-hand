"""Today's St Petersburg from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-northwestern-russia-2026"
FILE = "northwestern-fed-district-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/russia/northwestern-fed-district/{FILE}", "f98940b81370a87c9eac24dbf0799f99")]
