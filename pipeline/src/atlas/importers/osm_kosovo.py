"""Today's Kosovo from OpenStreetMap (osm.py reads it), for the ground of a battle."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-kosovo-2026"
FILE = "kosovo-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/kosovo/{FILE}", "6735847c10ae73710a2e9f9e7cfa1c09")]
