"""Today's hills, rivers and dongas around Isandlwana and Rorke's Drift from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-south-africa-2026"
FILE = "south-africa-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/africa/south-africa/{FILE}", "bc977d2ce5a9d43425c23cc0937500a0")]
