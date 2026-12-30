"""Today's Barcelona from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-cataluna-2026"
FILE = "cataluna-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/spain/cataluna/{FILE}", "ae73dd76ad5f9903588d65cda8b1e8f8")]
