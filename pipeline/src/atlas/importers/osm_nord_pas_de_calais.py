"""Today's Nord and Pas-de-Calais from OpenStreetMap (osm.py reads it), for the ground of a battle."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-nord-pas-de-calais-2026"
FILE = "nord-pas-de-calais-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/france/nord-pas-de-calais/{FILE}", "f9ede8f0485ff18b279bea3f4de24c30")]
