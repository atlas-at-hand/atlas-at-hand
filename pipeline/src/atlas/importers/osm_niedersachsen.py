"""Today's Lower Saxony from OpenStreetMap (osm.py reads it), for the ground of a battle."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-niedersachsen-2026"
FILE = "niedersachsen-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/germany/niedersachsen/{FILE}", "3be8727105454cc0127e99e77c23e8d0")]
