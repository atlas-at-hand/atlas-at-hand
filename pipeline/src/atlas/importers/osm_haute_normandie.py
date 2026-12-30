"""Today's Upper Normandy from OpenStreetMap (osm.py reads it), for Rouen's streets in the story of Joan of Arc."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-haute-normandie-2026"
FILE = "haute-normandie-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/france/haute-normandie/{FILE}", "9ac8a044df940ae7d8e7ef926f130619")]
