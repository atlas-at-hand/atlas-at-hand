"""Today's Kyūshū in Japan from OpenStreetMap (osm.py reads it), for the grounds of Hakata Bay and of Nagasaki in August 1945."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-kyushu-2026"
FILE = "kyushu-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/japan/kyushu/{FILE}", "972d1f2a8eed21c9a0b8d4100ab522e0")]
