"""Houses that OpenStreetMap lacks, most of all in the western suburbs, from Overture Maps.

Overture keeps OpenStreetMap's outlines and fills in others that programs found in pictures from the air. Those join
houses that share a wall, so the large ones are cut into lots again.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import numpy as np
import shapely

from atlas.derivations import city
from atlas.derivations.city import place
from atlas.derivations.city.buildings import clean
from atlas.derivations.city.lots import halves
from atlas.derivations.city.today import Outline, dice
from atlas.fetch import raw_path
from atlas.importers import overture

SOURCE_ID = "overture-athens-2026"
# Smaller ones are sheds, or scraps of a wrong outline, in square metres.
SMALLEST = 50
# An outline larger than this with this many others close by is a row of houses, and elsewhere it is a hall.
ROW, NEIGHBOURS, CLOSE = 480, 14, 110
LOT = 300
# An outline that shares more than this of its ground with one of OpenStreetMap's is the same building.
SAME = 0.12


def missing(rows: list[Outline], data_dir: Path, closed: shapely.Geometry, source_id: str = SOURCE_ID) -> list[Outline]:
    """Houses of Overture where `rows` has none. Other cities name their own file of Overture."""
    file = raw_path(data_dir, city.lock(source_id).get(overture.FILE).sha256)
    found = [h for h in overture.read(file) if not h.underground and h.dataset != "OpenStreetMap"]
    shapes = [p for h in found for p in shapely.get_parts(place.plane(h.shape)) if p.geom_type == "Polygon"]
    names = [h.id for h in found for p in shapely.get_parts(h.shape) if p.geom_type == "Polygon"]
    return unmapped(rows, shapes, names, closed)


def unmapped(rows: list[Outline], shapes: Sequence[shapely.Polygon], names: list[str], closed: shapely.Geometry, smallest: float = SMALLEST) -> list[Outline]:
    """Those of `shapes`, on the city's plane, that are not in `rows` yet, with large ones among many others cut into lots.
    Those whose middle lies on `closed` ground and those under `smallest` square metres are left out."""
    middles = shapely.get_coordinates(shapely.centroid(shapes))
    inside = (np.abs(middles).max(axis=1) < place.HALF * 0.985) & (shapely.area(shapes) > smallest) & ~shapely.contains_xy(closed, middles[:, 0], middles[:, 1])
    shapes, names, middles = [s for s, on in zip(shapes, inside, strict=True) if on], [n for n, on in zip(names, inside, strict=True) if on], middles[inside]
    shapes = [shapely.make_valid(s) for s in shapes]

    known = [r.shape for r in rows]
    mine, theirs = shapely.STRtree(known).query(shapes, predicate="intersects")
    shared = np.zeros(len(shapes))
    np.add.at(shared, mine, shapely.area(shapely.intersection(np.array(shapes, dtype=object)[mine], np.array(known, dtype=object)[theirs])))
    new = shared < SAME * shapely.area(shapes)
    spots = shapely.points(np.vstack([middles, [(r.middle.x, r.middle.y) for r in rows]]))
    near = np.bincount(shapely.STRtree(spots).query(spots[:len(shapes)], predicate="dwithin", distance=CLOSE)[0], minlength=len(shapes))
    out = []
    for i in np.flatnonzero(new).tolist():
        row = near[i] > NEIGHBOURS and shapes[i].area > ROW
        for shape in place.polygons(shapes[i]):
            pieces = halves(shapely.Polygon(shape.exterior), LOT, 0.0, dice(names[i])) if row else [shape]
            for part, piece in enumerate(pieces):
                outline = clean(piece, 1.4)
                if outline is not None and outline.area > smallest:
                    out.append(Outline(f"{names[i]}.{part}", {"building": "yes"}, outline, outline.centroid))
    return out
