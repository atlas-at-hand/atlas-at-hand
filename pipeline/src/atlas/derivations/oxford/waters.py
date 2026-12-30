"""The Thames, the Cherwell and their arms through time.

The rivers run as OpenStreetMap has them today, since where their arms lay before is known only in places. Lakes that were dug
or dammed have a year by hand, and all other still water around the city is a gravel pit that filled after the war.
"""

from __future__ import annotations

import shapely

from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.derivations.moscow import waters as moscow_waters
from atlas.importers.osm import Feature


def ages(geography: dict, features: list[Feature], river: shapely.Geometry, water: shapely.Geometry) -> Waters:
    """Today's water, and all water until each year in which some of it was dug."""
    later = moscow_waters.dug(geography, features)
    known = shapely.union_all([river.buffer(5), *(shape for _, shape in later)])
    pits = [p for p in place.polygons(water.difference(river)) if not known.contains(p.representative_point())]
    later.append((place.year(geography["pits"]), shapely.union_all(pits).buffer(1)))
    out = []
    for year in sorted({year for year, _ in later}):
        gone = shapely.union_all([shape for since, shape in later if since >= year])
        out.append((year, water.difference(gone).buffer(-2).buffer(2)))
    return Waters(water, [*out, (place.NOW, water)])
