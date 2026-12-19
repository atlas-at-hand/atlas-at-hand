"""Today's New York from OpenStreetMap (osm.py reads it). The city's square holds parts of the states of New York and New
Jersey, which Geofabrik cuts into two extracts. A feature on the border, which runs down the Hudson and through the
harbour, is in both of them, and derivations/new_york/ keeps it once."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-new-york-new-jersey-2026"
FILES = {"new-york-260101.osm.pbf": "51138fb8050e6bea50fc77c4335539a2", "new-jersey-260101.osm.pbf": "aef6aa067f6f165473b6b72edc2beff8"}
DOWNLOADS = [Download(name, f"https://download.geofabrik.de/north-america/us/{name.split('-260101')[0]}/{name}", md5) for name, md5 in FILES.items()]
