"""Today's Dubrovnik and Istria from OpenStreetMap (osm.py reads it), Istria for the shores of the northern Adriatic."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-croatia-2026"
FILE = "croatia-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/croatia/{FILE}", "7c012aaadf41494be8b6990df7059590")]
