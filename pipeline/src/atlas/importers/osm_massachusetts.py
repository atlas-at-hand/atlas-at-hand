"""Today's Massachusetts from OpenStreetMap (osm.py reads it), for the ground of an event."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-massachusetts-2026"
FILE = "massachusetts-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/north-america/us/massachusetts/{FILE}", "1a2b75b709d5f7690822964d5d34397b")]
