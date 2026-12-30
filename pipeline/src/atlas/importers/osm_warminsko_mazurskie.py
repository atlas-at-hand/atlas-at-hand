"""Today's Warmia and Mazury from OpenStreetMap (osm.py reads it), for the ground of a battle."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-warminsko-mazurskie-2026"
FILE = "warminsko-mazurskie-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/poland/warminsko-mazurskie/{FILE}", "5c1a094b2e36d877aa05d209698ba454")]
