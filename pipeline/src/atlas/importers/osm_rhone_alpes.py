"""Today's Rhône-Alpes from OpenStreetMap (osm.py reads it), in Geofabrik's extract, which holds the whole of Lyon's square."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-rhone-alpes-2026"
FILE = "rhone-alpes-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/france/rhone-alpes/{FILE}", "fed12511f981275fa2d0309d1ab00b53")]
