"""Today's Seoul from OpenStreetMap, in the extract of South Korea (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-south-korea-2026"
FILE = "south-korea-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/south-korea/{FILE}", "cd66244c587cab4c3f2be7950373b696")]
