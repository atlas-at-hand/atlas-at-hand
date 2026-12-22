"""Today's Samarkand and Bukhara from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-uzbekistan-2026"
FILE = "uzbekistan-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/uzbekistan/{FILE}", "f48009b56ba6965eef3b9743b3143117")]
