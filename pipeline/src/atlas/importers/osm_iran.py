"""Today's Isfahan, Persepolis, Shiraz and Susa from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-iran-2026"
FILE = "iran-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/iran/{FILE}", "a61b79115cd142d9d82974d570d02400")]
