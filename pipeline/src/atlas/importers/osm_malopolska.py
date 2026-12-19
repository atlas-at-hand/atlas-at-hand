"""Today's Kraków from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-malopolskie-2026"
FILE = "malopolskie-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/poland/malopolskie/{FILE}", "b5d717d32823fbfaeda18790c9ddad1f")]
