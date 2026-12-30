"""Today's Hubei from OpenStreetMap (osm.py reads it), for the ground of a battle."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-hubei-2026"
FILE = "hubei-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/china/hubei/{FILE}", "1c928edd2f5d22b25048082359e2de45")]
