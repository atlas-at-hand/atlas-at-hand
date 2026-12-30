"""Today's Guangzhou from OpenStreetMap, in the extract of the province of Guangdong (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-guangdong-2026"
FILE = "guangdong-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/china/guangdong/{FILE}", "e2ecfc5a5c5b9097b76ae3ffba10f264")]
