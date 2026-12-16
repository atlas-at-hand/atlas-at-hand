"""Today's Rome from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-centro-2026"
FILE = "centro-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/italy/centro/{FILE}", "0d42aea58dbc20a12b01c7db681d08e6")]
