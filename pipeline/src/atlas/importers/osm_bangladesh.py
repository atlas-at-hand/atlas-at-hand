"""Today's shore, lakes and rivers of the Ganges delta in Bangladesh, from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-bangladesh-2026"
FILE = "bangladesh-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/bangladesh/{FILE}", "317c45deef39b155242845931d383b18")]
