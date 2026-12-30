"""Today's Haiti, with the Dominican Republic, from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-haiti-2026"
FILE = "haiti-and-domrep-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/central-america/haiti-and-domrep/{FILE}", "20cf4f5f2f8ec1f83adc95be011b8620")]
