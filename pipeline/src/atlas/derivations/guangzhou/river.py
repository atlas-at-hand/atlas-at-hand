"""The Pearl River at Guangzhou, which was about two kilometres wide at the old city when Panyu was founded.

content/guangzhou/geography.yaml gives both banks of the front channel in some years, as lines from west to east. The
river of an age is what lies between the banks in the middle of that age, together with today's river, which it never
falls short of. Seoul's rules (seoul/waters.py) join it with the city's other waters.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import rough
from atlas.derivations.city import place

# The banks are compared at places this many degrees of longitude apart, about 100 metres.
STEP = 0.001


def _bank(entries: list[dict], side: str, year: float) -> list[tuple[float, float]]:
    """A bank in a year as places on the plane, evenly between the drawn years before and after it."""
    lines = [np.array(e[side]) for e in entries]
    lon = np.arange(max(line[0, 1] for line in lines), min(line[-1, 1] for line in lines) + STEP / 2, STEP)
    drawn = np.array([np.interp(lon, line[:, 1], line[:, 0]) for line in lines])
    years = np.array([place.year(e["year"]) for e in entries], float)
    lat = [np.interp(year, years, column) for column in drawn.T]
    return [place.spot(p) for p in zip(lat, lon, strict=True)]


def between(entries: list[dict], year: float) -> BaseGeometry:
    """The water between the banks in a year, its edges as uneven as real ones."""
    shape = shapely.Polygon([*_bank(entries, "north", year), *_bank(entries, "south", year)[::-1]])
    return rough(shapely.make_valid(shape), 14, 260)


def ages(geography: dict) -> list[dict]:
    """The river of each age as entries of the geography's waters."""
    entry = geography["river"]
    out, since = [], place.here().first
    for until in map(place.year, entry["until"]):
        out.append({"name": "The Pearl River", "from": since, "to": until + 1, "shape": between(entry["banks"], (since + until) / 2)})
        since = until + 1
    return out
