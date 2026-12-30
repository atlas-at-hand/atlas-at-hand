"""Today's Hong Kong from OpenStreetMap, in Geofabrik's extract of the territory (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-hong-kong-2026"
FILE = "hong-kong-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/china/hong-kong/{FILE}", "5581b0345970cc3a172c4982fea73acb")]
