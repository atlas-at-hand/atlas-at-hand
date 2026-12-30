"""Today's Venice and Ravenna from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-nord-est-2026"
FILE = "nord-est-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/italy/nord-est/{FILE}", "fb432982d5531becdccdfb7bef13a225")]
