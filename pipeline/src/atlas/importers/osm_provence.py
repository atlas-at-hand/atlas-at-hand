"""Today's Provence from OpenStreetMap (osm.py reads it), in Geofabrik's extract, which holds the whole of Marseille's square."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-provence-2026"
FILE = "provence-alpes-cote-d-azur-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/france/provence-alpes-cote-d-azur/{FILE}", "bcede1495cbc4293700a1ea196550cf4")]
