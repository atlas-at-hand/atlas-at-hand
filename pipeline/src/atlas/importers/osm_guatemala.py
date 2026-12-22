"""Today's Tikal, with the rest of Guatemala, from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-guatemala-2026"
FILE = "guatemala-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/central-america/guatemala/{FILE}", "808bb7b154217a0fb4b1273e7a907706")]
