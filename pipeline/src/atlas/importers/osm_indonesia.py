"""Today's Indonesia from OpenStreetMap (osm.py reads it), for the ground of an event."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-indonesia-2026"
FILE = "indonesia-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/{FILE}", "4dfb97cb3a59aac6bc97f274a7639c3a")]
