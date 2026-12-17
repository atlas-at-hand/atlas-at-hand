"""Today's Berlin from OpenStreetMap (osm.py reads it). Geofabrik's extract of Brandenburg holds Berlin too, and the
city's square reaches into Brandenburg at its corners."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-brandenburg-2026"
FILE = "brandenburg-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/germany/{FILE}", "0e3c1b7fc3ec08ddb5463e75fa1766d6")]
