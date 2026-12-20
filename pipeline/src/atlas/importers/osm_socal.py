"""Today's Los Angeles from OpenStreetMap (osm.py reads it). Its buildings were imported in 2016 and 2017 from Los
Angeles County's outlines (LARIAC), most of them with their height and the year the assessor gives (start_date)."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-southern-california-2026"
FILE = "socal-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/north-america/us/california/socal/{FILE}", "a93db5ac5603e2c38ff35e57bc964338")]
