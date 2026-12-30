"""Today's water of the province of Hebei from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-hebei-2026"
FILE = "hebei-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/china/hebei/{FILE}", "5e697b54b876854b6aaee8d11c8c3a48")]
