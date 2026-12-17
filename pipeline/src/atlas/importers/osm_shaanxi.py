"""Today's Xi'an from OpenStreetMap, in the extract of the province of Shaanxi (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-shaanxi-2026"
FILE = "shaanxi-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/china/shaanxi/{FILE}", "87075b78acbe61d6c36c134c55e5e477")]
