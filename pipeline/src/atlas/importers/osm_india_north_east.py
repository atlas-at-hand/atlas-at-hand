"""The rivers that come from Assam, Meghalaya and Tripura to the Ganges delta, from OpenStreetMap (osm.py reads it)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-india-north-east-2026"
FILE = "north-eastern-zone-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/asia/india/north-eastern-zone/{FILE}", "e5b83cb7791ed51e503c601729977d07")]
