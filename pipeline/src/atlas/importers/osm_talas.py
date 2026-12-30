"""Today's rivers around the Talas from OpenStreetMap (osm.py reads it). The river runs from Kyrgyzstan into Kazakhstan, and
Geofabrik has an extract for each."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-kazakhstan-kyrgyzstan-2026"
FILES = {"kazakhstan-260101.osm.pbf": "7a3b1f56bddc8101453a765ef9e07daf", "kyrgyzstan-260101.osm.pbf": "9a5762abbb275381f3dbb1e5ba0338a7"}
DOWNLOADS = [Download(name, f"https://download.geofabrik.de/asia/{name.split('-260101')[0]}/{name}", md5) for name, md5 in FILES.items()]
