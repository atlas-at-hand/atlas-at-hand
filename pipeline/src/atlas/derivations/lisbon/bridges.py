"""The viaducts of the Vasco da Gama Bridge, on both sides of its cable-stayed span, which is a landmark."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place

NAME, OPENED = "Ponte Vasco da Gama", 1998
# The landmark's middle, and half its length with the side spans: 420 m between the towers and 203 m on each side.
MIDDLE, HALF_SPAN = (38.78584, -9.08807), 413.0
# The deck at the ends of the landmark, and the lowest the viaducts go over the water, in metres.
HIGH, LOW, CLIMB = 50.0, 14.0, 0.03


def viaducts(features: list) -> list[dict]:
    """The viaducts as strips with piers, falling from the cable-stayed span to a low level across the estuary."""
    pieces = [place.plane(f.shape) for f in features
              if f.tags.get("name") == NAME and f.tags.get("bridge") and f.shape.geom_type == "LineString"]
    if not pieces:
        return []
    road = max(shapely.get_parts(shapely.line_merge(shapely.union_all(pieces))), key=lambda s: s.length)
    middle = shapely.Point(place.spot(MIDDLE))
    inside = shapely.box(-place.HALF + 100, -place.HALF + 100, place.HALF - 100, place.HALF - 100)
    out = []
    for part in shapely.get_parts(road.intersection(inside).difference(middle.buffer(HALF_SPAN))):
        if part.length < 50:
            continue
        points = np.array(part.segmentize(20.0).coords)
        away = shapely.distance(middle, shapely.points(points)) - HALF_SPAN
        deck = np.maximum(HIGH - away * CLIMB, LOW)
        out.append({"kind": "bridge", "name": "Vasco da Gama Bridge", "from": OPENED, "to": place.NOW, "width": 30,
                    "height": round(float(deck.max() + 2), 1), "surface": "concrete", "span": 80,
                    "points": np.round(np.column_stack([points, np.full(len(points), -2.0), deck]), 1).tolist()})
    return out
