"""Today's London from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-greater-london-2026"
FILE = "greater-london-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/united-kingdom/england/{FILE}", "3d87a7243f057063ef428fb36f1c67a4")]
