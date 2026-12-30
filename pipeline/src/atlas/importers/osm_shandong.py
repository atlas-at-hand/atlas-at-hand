"""Today's water of the province of Shandong from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-shandong-2026"
FILE = "shandong-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/china/shandong/{FILE}", "9f9aff605c9ce6fdf15662d71f55e4c9")]
