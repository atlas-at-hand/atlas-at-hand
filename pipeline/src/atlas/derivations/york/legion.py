"""The barracks and other buildings inside the fortress of York, laid out by rule.

Little of the inside is known: the four gates and the three main streets, four barrack blocks behind the south-west front
with their length along the fortress, a colonnade by the via decumana and a bath house of the 4th century. The rest
follows the plan that Roman fortresses share, with pairs of long barracks in the front and the back, and stores, a
hospital and workshops beside the headquarters in the middle. Timber came first, and stone from the early 2nd century.
"""

from __future__ import annotations

from collections.abc import Iterator

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed

# Width of a barrack block and of the lanes behind and before it, in metres. One was 39 feet wide.
WIDE, LANES = 12.0, (3.5, 6.5)
# Metres from the front of the fortress along its length: the ranks of barracks before and behind the middle range.
FRONT, BACK, MIDDLE = ((17, 88), (95, 166)), ((304, 374), (382, 452)), (212, 290)
# The houses of the tribunes, along the via principalis.
TRIBUNES = (172, 192)
# The road inside the ramparts, half the width of the via praetoria and of the ground of the headquarters.
MARGIN, STREET, PRINCIPIA = 17.0, 6.0, 40.0
# When the first buildings went up, when stone took the place of timber, when much was built again, and when the last fell in.
TIMBER, STONE, AGAIN, LEFT = (71, 72), (108, 135), (290, 320), (385, 440)


def _plots(length: float, width: float) -> Iterator[tuple[float, float, float, float]]:
    """Each building as its first and last metre along the fortress and across it."""
    middle = width / 2
    for low, high in ((MARGIN, middle - STREET), (middle + STREET, width - MARGIN)):
        for first, last in (*FRONT, *BACK):
            at, turn = low, 0
            while at + WIDE <= high:
                yield first, last, at, at + WIDE
                at += WIDE + LANES[turn % 2]
                turn += 1
        # Tribunes' houses side by side along the via principalis.
        for a in np.arange(low, high - 26, 32):
            yield TRIBUNES[0], TRIBUNES[1], a, a + 26
    for low, high in ((MARGIN, middle - PRINCIPIA - 6), (middle + PRINCIPIA + 6, width - MARGIN)):
        # Granaries, stores and workshops, across the middle range.
        at = low
        while at + 14 <= high:
            yield MIDDLE[0], MIDDLE[0] + 33, at, at + 14
            yield MIDDLE[0] + 41, MIDDLE[1], at, at + 14
            at += 21


def barracks(entry: dict, seed: int = 71) -> list[Building]:
    """`entry` gives the west corner of the fortress, its bearing, and its length and width in metres."""
    rng = np.random.default_rng(seed)
    x, y = place.spot(entry["corner"])
    a = np.radians(entry["bearing"])
    ahead, across = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
    out = []
    for u0, u1, v0, v1 in _plots(entry["length"], entry["width"]):
        corners = [np.array([x, y]) + ahead * u + across * v for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
        shape = shapely.geometry.polygon.orient(shapely.Polygon(corners))
        years = [int(rng.integers(*span)) for span in (TIMBER, STONE, AGAIN, LEFT)]
        for kind, start, end in zip(("house", "insula", "insula"), years[:-1], years[1:], strict=True):
            # The last rebuilding left some blocks empty.
            if start > 280 and rng.random() < 0.25:
                continue
            height = rng.uniform(3.0, 3.6) if kind == "house" else rng.uniform(3.6, 4.6)
            out.append(roofed(Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000))), 0.42))
    return out
