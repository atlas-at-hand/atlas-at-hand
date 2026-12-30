"""Today's southern Russia from OpenStreetMap (osm.py reads it), for the ground of Stalingrad."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-southern-russia-2026"
FILE = "south-fed-district-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/russia/south-fed-district/{FILE}", "4c869a40063c5700947089261d5a061d")]
