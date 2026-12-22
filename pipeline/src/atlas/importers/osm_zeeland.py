"""Today's Sluis from OpenStreetMap (osm.py reads it), for the corner of Bruges' surroundings beyond the Dutch border."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-zeeland-2026"
FILE = "zeeland-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/netherlands/zeeland/{FILE}", "ca611f846bfebd7982ca5a12d76ea511")]
