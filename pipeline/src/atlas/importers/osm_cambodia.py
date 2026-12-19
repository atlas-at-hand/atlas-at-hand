"""Today's Angkor and Siem Reap, with the rest of Cambodia, from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-cambodia-2026"
FILE = "cambodia-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/cambodia/{FILE}", "f823ef906709ce81d34d6d5bb79097a4")]
