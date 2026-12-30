"""Today's Athens, Corinth, Olympia, Sparta, Thessaloniki and other places of Greece from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-greece-2026"
FILE = "greece-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/greece/{FILE}", "a43a6705bfea78ce7635f24ce4ab2496")]
