"""Today's Bruges from OpenStreetMap (osm.py reads it), in the extract of the whole country, as Geofabrik has none of Flanders."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-belgium-2026"
FILE = "belgium-260101.osm.pbf"
DOWNLOADS = [Download(FILE, f"https://download.geofabrik.de/europe/belgium/{FILE}", "650c6583ba14f462ade6328f32ab9ded")]
