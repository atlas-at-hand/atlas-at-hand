"""The Daugava at Riga, its islands, the Rīdzene and the moats in every age.

Two old plans say where the river ran before today's map: Colonel Novitskoff's survey of 1843, read by eye, and the town
of 1939, traced by script. content/riga/water.json holds the water of each inside its frame, and until when the
river is drawn from it. Beyond the frames the river is today's in every age. Where the plan of 1939 changed to today's
map part by part, `later` gives each part its own year. The waters that were dug, that are gone, or that are only ponds
are in content/riga/geography.yaml, as in St Petersburg (st_petersburg/waters.py).
"""

from __future__ import annotations

import json
from pathlib import Path

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place, shores
from atlas.derivations.st_petersburg import waters as petersburg
from atlas.importers.osm import Feature

PLANS = "water.json"


def _drawn(rings: list) -> BaseGeometry:
    """An area with its islands, from places in latitude and longitude."""
    outer, *islands = ([place.spot(p) for p in ring] for ring in rings)
    return shapely.make_valid(shapely.Polygon(outer, islands))


def _plans(folder: Path) -> list[tuple[int, BaseGeometry, BaseGeometry]]:
    """For each plan, and each part of one that has its own year: until when it holds, where, and its water."""
    out = []
    for plan in json.loads((folder / PLANS).read_text())["plans"]:
        water, rest = shapely.union_all([_drawn(rings) for rings in plan["water"]]), place.area(plan["frame"])
        for part in plan.get("later", []):
            frame = place.area(part["frame"]).intersection(rest)
            out.append((part["until"], frame, water.intersection(frame)))
            rest = rest.difference(frame)
        out.append((plan["until"], rest, water.intersection(rest)))
    return sorted(out, key=lambda plan: plan[0])


def waters(geography: dict, features: list[Feature], whole: BaseGeometry, inland: list[shapely.Polygon], folder: Path) -> shores.Waters:
    """Today's water, and all water until each year in which something changed."""
    plans = _plans(folder)
    made = petersburg.waters({**geography, "fills": []}, features, whole, inland, corners=2)
    # What people dug and what is gone lies on top of the plans.
    lost = [(place.year(e["from"]), place.year(e["to"]), petersburg._shapes(e, {})) for e in geography["lost"]]
    ends = [until for until, _ in made.ages]
    ages = []
    for until in sorted({until for until, _, _ in plans} | {until for until in ends if until != place.NOW}):
        shape = next(shape for end, shape in made.ages if end >= until)
        # The oldest plan that still holds counts first.
        for end, frame, water in reversed(plans):
            if until <= end:
                shape = shape.difference(frame).union(water)
        shape = shapely.union_all([shape, *(s for start, end, s in lost if start < until <= end)])
        ages.append((until, shores.without_specks(shape.buffer(1.5, 2).buffer(-1.5, 2).simplify(0.5))))
    return shores.Waters(whole, [*ages, (place.NOW, whole)])
