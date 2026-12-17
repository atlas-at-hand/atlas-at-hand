"""Today's Cusco from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-peru-2026"
FILE = "peru-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/south-america/peru/{FILE}", "84a999c691561b52146f605b79d6ab9d")]
