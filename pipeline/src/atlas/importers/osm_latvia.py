"""Today's Riga from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-latvia-2026"
FILE = "latvia-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/latvia/{FILE}", "21891f2a30eb2fc8de842c5c60956f6c")]
