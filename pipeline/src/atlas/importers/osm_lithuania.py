"""Today's Vilnius from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-lithuania-2026"
FILE = "lithuania-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/lithuania/{FILE}", "4a90b13acc42c6343a7e8e450cbd2221")]
