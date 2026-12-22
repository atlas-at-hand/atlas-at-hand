"""Today's Agra and Varanasi from OpenStreetMap (osm.py reads it). Geofabrik cuts India into zones, and both lie in the central one."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-india-central-2026"
FILE = "central-zone-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/india/central-zone/{FILE}", "fd3dada9bf9f3cce1771f5e764595eda")]
