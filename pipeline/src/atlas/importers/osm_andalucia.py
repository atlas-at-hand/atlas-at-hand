"""Today's Córdoba from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-andalucia-2026"
FILE = "andalucia-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/spain/andalucia/{FILE}", "004938b887978c2e22704c95fb5911ca")]
