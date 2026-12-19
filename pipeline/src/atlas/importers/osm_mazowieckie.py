"""Today's Warsaw from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-mazowieckie-2026"
FILE = "mazowieckie-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/poland/mazowieckie/{FILE}", "ab9d204fde89e071e8f394b81534f84e")]
