"""Today's Damascus, Palmyra and Aleppo from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-syria-2026"
FILE = "syria-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/syria/{FILE}", "9939da3a4d0234e860f412645688163e")]
