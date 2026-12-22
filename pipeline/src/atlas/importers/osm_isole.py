"""Today's Syracuse from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-isole-2026"
FILE = "isole-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/italy/isole/{FILE}", "68692b6c0d9bebba94b6b98ec7358823")]
