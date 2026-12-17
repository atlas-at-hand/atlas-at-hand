"""Today's Kyoto, with the region of Kansai around it, from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-kansai-2026"
FILE = "kansai-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/japan/kansai/{FILE}", "70a24dee0cfdc77b16b9e243d5f42c0d")]
