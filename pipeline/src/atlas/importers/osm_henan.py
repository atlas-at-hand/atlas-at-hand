"""Today's Luoyang from OpenStreetMap, in the extract of the province of Henan (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-henan-2026"
FILE = "henan-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/china/henan/{FILE}", "35b7a623668f4ce18a22976aa92a8825")]
