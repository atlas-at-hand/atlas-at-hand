"""Today's Washington from OpenStreetMap (osm.py reads it). The city's square holds parts of the District of Columbia,
Maryland and Virginia, which Geofabrik cuts into three extracts. A feature on a border is in more than one of them, and
derivations/washington/ keeps it once."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-dc-maryland-virginia-2026"
FILES = ("district-of-columbia-260101.osm.pbf", "maryland-260101.osm.pbf", "virginia-260101.osm.pbf")
DOWNLOADS = [Download(name, f"https://download.geofabrik.de/north-america/us/{name}", None) for name in FILES]
