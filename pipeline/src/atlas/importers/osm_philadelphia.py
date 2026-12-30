"""Today's Philadelphia from OpenStreetMap (osm.py reads it). The Delaware is the state line, so the city's square needs
Geofabrik's extracts of Pennsylvania and of New Jersey. A feature on the river is in both, and derivations/philadelphia/
keeps it once."""

from atlas.fetch import Download

SOURCE_ID = "openstreetmap-pennsylvania-new-jersey-2026"
STATES = ("pennsylvania", "new-jersey")
FILES = tuple(f"{state}-260101.osm.pbf" for state in STATES)
DOWNLOADS = [Download(name, f"https://download.geofabrik.de/north-america/us/{state}/{name}", None) for state, name in zip(STATES, FILES, strict=True)]
