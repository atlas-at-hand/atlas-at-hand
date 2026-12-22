"""Today's Cahokia and St. Louis from OpenStreetMap (osm.py reads it). The city's square holds parts of Missouri and
Illinois, which Geofabrik cuts into two extracts. A feature on the border, which runs down the Mississippi, is in both of
them, and derivations/cahokia/ keeps it once."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-missouri-illinois-2026"
FILES = {"missouri-260101.osm.pbf": "239b4e151c30245577a44ea3f4154ed4", "illinois-260101.osm.pbf": "5d3c1e8a3b57512a3a66287dd1e39f93"}
DOWNLOADS = [Download(name, f"https://download.geofabrik.de/north-america/us/{name.split('-260101')[0]}/{name}", md5) for name, md5 in FILES.items()]
