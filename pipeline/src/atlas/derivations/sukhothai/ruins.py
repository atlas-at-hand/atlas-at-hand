"""The lesser temples of Sukhothai, whole at first and in ruins since, on the outlines and points that OpenStreetMap has of them.

An outline tagged as a ruin becomes a hall or a stupa as in Ayutthaya (ayutthaya/ruins.py). A temple that is only a point, those of
content/sukhothai/ruins.yaml, gets a small hall towards the east, a stupa behind it and a few small ones around them, by rule. Of the 200 small
stupas of Wat Mahathat those that no outline shows are laid out by chance in its grounds. Nobody has published the year of each, so all but
those in the grounds of a dated temple get one by chance between `FOUNDED`. Those inside the walls fall between `INSIDE`, and those outside
between `OUTSIDE`, when most of the people had been led away.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.ayutthaya.ruins import SCRAP, _temple, ruined
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean
from atlas.derivations.city.today import dice
from atlas.importers.osm import Feature

FOUNDED = (1260, 1385, 1470)
INSIDE, OUTSIDE = (1600, 1793), (1560, 1640)
# Metres: a point this near to an outline of a ruin is the same temple.
NEAR = 28.0
# Small stupas of Wat Mahathat, and the metres across each.
STUPAS, SMALL = 200, (2.0, 4.2)


def outlines(features: list[Feature], taken: set[str]) -> list[tuple[str, shapely.Polygon]]:
    """The ruins that OpenStreetMap draws as buildings, but for the landmarks'."""
    out, seen = [], set()
    for f in features:
        if f.id in taken or f.id in seen or not f.shape.geom_type.endswith("Polygon") or not ruined(f):
            continue
        seen.add(f.id)
        for part, piece in enumerate(place.polygons(place.plane(f.shape))):
            shape = clean(piece, 0.4)
            if shape is not None and shape.area >= SCRAP and max(abs(shape.centroid.x), abs(shape.centroid.y)) < place.HALF * 0.98:
                out.append((f"{f.id}.{part}", shape))
    return out


def ruins(features: list[Feature], geography: dict, taken: set[str], held: BaseGeometry) -> list[Building]:
    """Every lesser temple with its ruin. Nothing stands on the land `held` by landmarks and water."""
    precincts = [(shapely.prepared.prep(place.area(t["area"])), place.year(t["year"])) for t in geography["temples"]]
    walled = shapely.prepared.prep(place.area(next(t["area"] for t in geography["towns"] if t["name"] == "Inside the walls")))
    drawn = [(name, shape) for name, shape in outlines(features, taken) if not held.contains(shape.centroid)]
    out: list[Building] = []

    def raise_(shape: shapely.Polygon, name: str, year: int | None = None) -> None:
        rng = dice(name)
        middle = shape.centroid
        own = next((year_ for area, year_ in precincts if area.contains(middle)), None)
        start = (year or own or int(rng.triangular(*FOUNDED))) + int(rng.integers(0, 30))
        out.extend(_temple(shape, start, rng, fall=max(int(rng.integers(*(INSIDE if walled.contains(middle) else OUTSIDE))), start + 40)))

    for name, shape in drawn:
        raise_(shape, name)
    known = shapely.STRtree([shape for _, shape in drawn])
    for entry in place.content("ruins"):
        x, y = place.spot(entry["at"])
        if len(known.query(shapely.Point(x, y), predicate="dwithin", distance=NEAR)):
            continue
        rng = dice(entry["name"])
        year = int(rng.triangular(*FOUNDED))
        for part, shape in enumerate(_plan(x, y, rng)):
            if not held.intersects(shape):
                raise_(shape, f"{entry['name']}.{part}", year)
    # The crowd of small stupas around the great tower.
    grounds = place.area(next(t["area"] for t in geography["temples"] if t["name"] == "Wat Mahathat")).buffer(-14)
    rng = dice("Wat Mahathat")
    stood = [shape for _, shape in drawn if grounds.contains(shape.centroid)]
    x0, y0, x1, y1 = grounds.bounds
    for _ in range(6000):
        if len(stood) >= STUPAS:
            break
        side = float(rng.uniform(*SMALL))
        shape = place.rectangle(float(rng.uniform(x0, x1)), float(rng.uniform(y0, y1)), side, side, 82)
        if grounds.contains(shape) and not held.intersects(shape) and all(shape.distance(other) > 1.6 for other in stood):
            stood.append(shape)
            raise_(shape, f"Wat Mahathat.{len(stood)}", 1345 + int(rng.integers(0, 90)))
    return out


def _plan(x: float, y: float, rng: np.random.Generator) -> list[shapely.Polygon]:
    """A small temple: a hall whose front looks east, a stupa behind it, and up to five small ones beside them."""
    turn = float(rng.normal(84, 6))
    ahead = np.array([np.sin(np.radians(turn)), np.cos(np.radians(turn))])
    aside = np.array([ahead[1], -ahead[0]])
    wide, deep, side = rng.uniform(7, 12), rng.uniform(13, 22), rng.uniform(5, 9.5)
    at = lambda front, right: np.array([x, y]) + ahead * front + aside * right  # noqa: E731
    out = [place.rectangle(*at(deep / 2, 0), wide, deep, turn), place.rectangle(*at(-side / 2 - 2, 0), side, side, turn)]
    for _ in range(int(rng.integers(0, 6))):
        small = rng.uniform(2.4, 3.6)
        spot = at(rng.uniform(-side - 4, deep), rng.choice((-1, 1)) * (wide / 2 + rng.uniform(4, 8)))
        shape = place.rectangle(*spot, small, small, turn)
        if not any(shape.intersects(other) for other in out):
            out.append(shape)
    return [shapely.geometry.polygon.orient(shape) for shape in out]
