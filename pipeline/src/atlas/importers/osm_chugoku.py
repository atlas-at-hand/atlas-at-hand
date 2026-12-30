"""Today's Chūgoku in Japan from OpenStreetMap (osm.py reads it), for the ground of Hiroshima in August 1945."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-chugoku-2026"
FILE = "chugoku-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/japan/chugoku/{FILE}", "5cc71ce1a7481115840848ee2d704625")]
