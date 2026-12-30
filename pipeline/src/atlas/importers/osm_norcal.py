"""Today's San Francisco Bay from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-northern-california-2026"
FILE = "norcal-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/north-america/us/california/norcal/{FILE}", "c1cbc881afd46b362c64fdcdf8a29347")]
