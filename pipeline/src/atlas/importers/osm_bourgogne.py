"""Today's Burgundy from OpenStreetMap (osm.py reads it), for the ground of a battle."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-bourgogne-2026"
FILE = "bourgogne-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/france/bourgogne/{FILE}", "316e993144db376f1791f8dc4ccf4bc4")]
