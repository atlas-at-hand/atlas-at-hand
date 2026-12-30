"""Today's York from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-north-yorkshire-2026"
FILE = "north-yorkshire-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/united-kingdom/england/north-yorkshire/{FILE}", "89f5c1a042ef9b817ec439f233a2e21f")]
