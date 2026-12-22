"""Today's Havana, with the rest of Cuba, from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-cuba-2026"
FILE = "cuba-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/central-america/cuba/{FILE}", "9637723aaab42115d76d09172f787ecf")]
