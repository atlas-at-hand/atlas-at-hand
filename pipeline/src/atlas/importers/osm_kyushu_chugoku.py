"""Today's Kyūshū and Chūgoku in Japan from OpenStreetMap (osm.py reads it), for the ground of Dan-no-ura. The strait of Kanmon lies
between the two extracts of osm_kyushu.py and osm_chugoku.py, and a ground names one source, so this one holds both files."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-kyushu-chugoku-2026"
FILES = {"kyushu-260101.osm.pbf": "972d1f2a8eed21c9a0b8d4100ab522e0", "chugoku-260101.osm.pbf": "5cc71ce1a7481115840848ee2d704625"}
DOWNLOADS = [Download(name, f"https://download.geofabrik.de/asia/japan/{name}", md5) for name, md5 in FILES.items()]
