"""Today's Prague from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-czech-republic-2026"
FILE = "czech-republic-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/czech-republic/{FILE}", "9ebda7d65279ff6a3984dfad23f6fcc1")]
