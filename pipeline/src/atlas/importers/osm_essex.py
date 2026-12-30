"""Today's waters and woods around Maldon from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-essex-2026"
FILE = "essex-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/united-kingdom/england/essex/{FILE}", "574ee9662a4f78ecd2a96d1b7c8f0d75")]
