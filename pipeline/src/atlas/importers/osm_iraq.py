"""Today's Baghdad, Babylon, Ur, Uruk, Samarra and Mosul from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-iraq-2026"
FILE = "iraq-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/iraq/{FILE}", "4ab167c34512427ab0a3f40977b99765")]
