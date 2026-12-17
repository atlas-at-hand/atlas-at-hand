"""Today's Amsterdam from OpenStreetMap (osm.py reads it). The extract of the whole country, as Noord-Holland's leaves
out the corner of Utrecht around Abcoude and part of the IJmeer that lie within 13 km of the Dam."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-netherlands-2026"
FILE = "netherlands-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/netherlands/{FILE}", "7cbd49291dc16f1e06fe34fd0a034358")]
