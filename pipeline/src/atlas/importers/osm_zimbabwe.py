"""Today's Great Zimbabwe and Masvingo, with the rest of Zimbabwe, from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-zimbabwe-2026"
FILE = "zimbabwe-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/africa/zimbabwe/{FILE}", "713382335d726c98de95db7ab879921d")]
