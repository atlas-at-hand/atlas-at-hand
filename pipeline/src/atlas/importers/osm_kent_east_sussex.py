"""Today's waters of Romney Marsh from OpenStreetMap (osm.py reads it). The marsh lies in Kent and East Sussex, which
are two of Geofabrik's extracts."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-kent-east-sussex-2026"
FILES = {
    "kent-260101.osm.pbf": "40682e9df5dbe88e212d62f7b6b700b2",
    "east-sussex-260101.osm.pbf": "cf78a2795777ff90d32fbec9f83b51a0",
}
DOWNLOADS = [Download(name, f"https://download.geofabrik.de/europe/united-kingdom/england/{name.split('-260101')[0]}/{name}", md5) for name, md5 in FILES.items()]
