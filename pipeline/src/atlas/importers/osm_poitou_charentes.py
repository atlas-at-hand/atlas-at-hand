"""Today's Poitou-Charentes from OpenStreetMap (osm.py reads it), for the ground of a battle."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-poitou-charentes-2026"
FILE = "poitou-charentes-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/france/poitou-charentes/{FILE}", "5cca5aec3b27e8968253058495bceac7")]
