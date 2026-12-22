"""Today's Cologne from OpenStreetMap (osm.py reads it), in Geofabrik's extract of the Regierungsbezirk Köln, which holds the
whole of the city's square."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-koeln-2026"
FILE = "koeln-regbez-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/germany/nordrhein-westfalen/koeln-regbez/{FILE}", "c61e6fc22a324024e9241719b465e20a")]
