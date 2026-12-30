"""Today's Trier from OpenStreetMap (osm.py reads it). The city's square crosses the Mosel and the Sauer into Luxembourg,
which Geofabrik keeps in an extract of its own. A feature on the border is in both, and derivations/trier/ keeps it once."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-rheinland-pfalz-luxembourg-2026"
FILES = {"rheinland-pfalz-260101.osm.pbf": ("germany/rheinland-pfalz", "40e313ae235817f13c59b2a931fe2d49"),
         "luxembourg-260101.osm.pbf": ("luxembourg", "7ebe55f9364e0b87d349c80c9838159b")}
DOWNLOADS = [Download(name, f"https://download.geofabrik.de/europe/{folder}/{name}", md5) for name, (folder, md5) in FILES.items()]
