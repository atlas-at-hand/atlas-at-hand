"""Today's buildings of Nara, with the years they were built.

The outlines are OpenStreetMap's, which in Japan were mostly traced from the maps of the Geospatial Information
Authority, so nearly every house is there. None has a year, and few a height, so the rules are Kyoto's
(kyoto/modern.py): halls in the precincts of temples and shrines take their precinct's year, a low house of wood in the
old town of Nara is a machiya of any time since the Edo period, and elsewhere hand-drawn outlines of the growing city
give the year before 1975, and satellites after it.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place, today
from atlas.derivations.city.buildings import clean
from atlas.derivations.kyoto import modern as kyoto
from atlas.importers.osm import Feature

# Beyond each distance from the middle, in metres, outlines smaller than so many square metres are left out, to keep the
# files small. Far out they are mostly sheds and the small houses of the suburbs, seen only from high up.
FAR = ((3500, 45), (6000, 80), (8500, 120))


def outlines(features: list[Feature], taken: set[str], part: int = 0, parts: int = 1) -> list:
    """Every building of today but the landmarks', with no class of structure and no measured height."""
    candidates = [f for f in features if "building" in f.tags and f.shape.geom_type.endswith("Polygon")][part::parts]
    out = []
    for row in today.outlines(candidates, taken):
        outline = _kept(row.shape)
        if outline is not None:
            out.append((today.Outline(row.name, row.tags, outline, outline.centroid), None, None))
    return out


def _kept(shape: shapely.Polygon) -> shapely.Polygon | None:
    middle = shape.centroid
    away = np.hypot(middle.x, middle.y)
    if shape.area < max([kyoto.SMALLEST, *(shed for far, shed in FAR if away > far)]):
        return None
    return clean(shape, 0.6)


buildings = kyoto.buildings
