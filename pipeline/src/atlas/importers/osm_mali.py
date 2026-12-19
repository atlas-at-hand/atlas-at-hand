"""Today's Timbuktu, with the rest of Mali, from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-mali-2026"
FILE = "mali-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/africa/mali/{FILE}", "b568a90ba17b5dfb77627518e226379b")]
