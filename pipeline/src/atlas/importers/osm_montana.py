"""Today's Montana, for the ground of the Little Bighorn, from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-montana-2026"
FILE = "montana-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/north-america/us/montana/{FILE}", "8b1211c7e1e8555b87b6008dfc53dd10")]
