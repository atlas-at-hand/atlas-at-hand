"""Today's Champagne-Ardenne from OpenStreetMap (osm.py reads it), for the ground of a battle."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-champagne-ardenne-2026"
FILE = "champagne-ardenne-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/france/{FILE}", "4b6b5f47ed30e57ef9f13574cc28923e")]
