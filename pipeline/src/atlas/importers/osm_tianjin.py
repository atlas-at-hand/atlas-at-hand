"""Today's water of the city of Tianjin from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-tianjin-2026"
FILE = "tianjin-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/china/tianjin/{FILE}", "3dd5219e5b5c8da7494c605d8c570d55")]
