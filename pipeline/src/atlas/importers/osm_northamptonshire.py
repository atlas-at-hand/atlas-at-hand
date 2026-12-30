"""Today's Northamptonshire from OpenStreetMap (osm.py reads it), for the ground of a battle."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-northamptonshire-2026"
FILE = "northamptonshire-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/united-kingdom/england/{FILE}", "36ed414d06986440a4cec70692382acc")]
