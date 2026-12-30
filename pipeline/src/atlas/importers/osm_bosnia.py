"""Today's Bosnia and Herzegovina from OpenStreetMap (osm.py reads it), for the ground of a story in Sarajevo."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-bosnia-herzegovina-2026"
FILE = "bosnia-herzegovina-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/bosnia-herzegovina/{FILE}", "f47d9a1038e94c6a0f58bd7bfd021f65")]
