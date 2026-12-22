"""The sea at Knossos and Heraklion in every age.

Today's coast is OpenStreetMap's. content/knossos/geography.yaml has what people built into it: the rocks and the mole
to the Koules from about 1300, the port of today from 1930 and the marinas. Before the Bronze Age
the sea stood some metres lower, which cannot be drawn from land heights alone, since the model of the ground has
nothing below the water. A strip of land along the whole coast stands for it: 120 metres wide before 3000 BCE and 70
before the first century, a token of a lower sea rather than a measurement. The streams of the plain are the map's
lines, as wide as the geography says.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.alexandria.waters import Changes
from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.derivations.troy.water import beds  # noqa: F401  (the same streams from lines of the map)

# How far out the shore lay, in metres, and until which year.
EARLY = ((120, "3000 BCE"), (70, 1))


def strip(sea: BaseGeometry, out: float) -> BaseGeometry:
    """The water within `out` metres of today's land, which was land while the sea stood lower."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    return window.difference(sea).buffer(out).intersection(sea).buffer(0)


def ages(geography: dict, today: BaseGeometry, sea: BaseGeometry) -> tuple[Waters, BaseGeometry]:
    """The water of every age, and what is sea today and was land before the Bronze Age."""
    changes = Changes(today, geography["waters"])
    # The older shores come first, so that the harbour works, which are later, win over them.
    changes.entries = [(strip(sea, out), [], [(place.here().first, place.year(until))]) for out, until in EARLY] + changes.entries
    return changes.waters(), changes.sunk()
