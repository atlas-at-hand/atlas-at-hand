"""The coast and rivers of today round Valencia, for the siege of 1093 and 1094 (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-valencia-2026"
FILE = "valencia-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/spain/valencia/{FILE}", "789f3094c004672aba94be5ff402b855")]
