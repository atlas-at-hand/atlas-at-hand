"""Today's waters of the Fens and the Wash from OpenStreetMap (osm.py reads it). Geofabrik cuts the Fens into four
extracts, and a feature that crosses the border of a county is in both of them."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-fens-2026"
FILES = {
    "lincolnshire-260101.osm.pbf": "23110aa0da762d204d73f7b64f29b3ac",
    "norfolk-260101.osm.pbf": "99572dcee084ef776b01845b372214f0",
    "cambridgeshire-260101.osm.pbf": "071d2e90bff5676cc8fb59270e4f3a47",
    "suffolk-260101.osm.pbf": "09c7cb384e28ddc57a96846106559f29",
}
DOWNLOADS = [Download(name, f"https://download.geofabrik.de/europe/united-kingdom/england/{name.split('-260101')[0]}/{name}", md5) for name, md5 in FILES.items()]
