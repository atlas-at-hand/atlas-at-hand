"""Today's Bavarian Swabia from OpenStreetMap (osm.py reads it), for the ground of a battle."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-schwaben-2026"
FILE = "schwaben-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/germany/bayern/schwaben/{FILE}", "683630505e72e0733671ee89aa1b2a36")]
