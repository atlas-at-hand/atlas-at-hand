"""Today's Milan and Genoa from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-nord-ovest-2026"
FILE = "nord-ovest-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/italy/nord-ovest/{FILE}", "1ec861b24dea84839ec2ac1a4d7d7cbe")]
