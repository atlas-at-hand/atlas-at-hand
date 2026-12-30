"""Today's Jerusalem, Hebron and Jericho from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-israel-and-palestine-2026"
FILE = "israel-and-palestine-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/israel-and-palestine/{FILE}", "5f0bc53c6b0d55cd340e8b733874a3cf")]
