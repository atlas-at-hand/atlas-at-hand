"""The rivers of today round Badajoz, for the battle of Sagrajas (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-extremadura-2026"
FILE = "extremadura-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/spain/extremadura/{FILE}", "adbc1fcf532897010f4c6a0dff15359a")]
