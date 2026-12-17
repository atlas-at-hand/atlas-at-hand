"""Today's Moscow from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-central-russia-2026"
FILE = "central-fed-district-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/russia/central-fed-district/{FILE}", "6094a6c2ae2a95a47327a23882da8cbe")]
