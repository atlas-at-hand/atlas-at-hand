"""The fields of each age, for a city whose ground places its fields and woods by them instead of by noise.

A city opts in by calling `write` and putting what it returns in its index as `fields`, and by setting `fields: 1` in
web/src/city/grounds/<city>.ts. There `tilled` in its ages is then the share of the fields under crops rather than hay,
and `strips` the share still in the strips of open fields before they were enclosed in blocks (web/src/city/ages.ts).
Its fields come from two places:

- `fields` in its geography.yaml: areas drawn by hand, each with the years it was farmed, such as the fields of a
  village on an old survey map. A later entry counts over an earlier one where they meet, and over today's farmland,
  so an entry `from: now` keeps today's farmland out of an area, such as a marsh drained in our time.
- today's farmland (the blue of land.webp) within about `reach` metres of a village of `villages` in geography.yaml,
  from the first year its houses stand. A village may give its own reach as `fields`, in metres, and 0 leaves it out.
  A field of today whose middle lies within the reach counts whole if it is smaller than WHOLE, so that the edge
  follows today's fields. Larger ones are cut along a line that wanders in and out by a third of the reach, so that
  the land of a village is not a circle.

Each cell holds one span of years, from the first to the last that any of these gives it, so a field that was given
up and farmed again later counts as farmed in between.
"""

from __future__ import annotations

import zlib
from pathlib import Path

import numpy as np
import shapely

from atlas.derivations.city import ground, place

# Years as codes of 12 bits: steps of two years from FIRST. 0 is never, and the highest code is still farmed today.
FIRST, STEP, LAST = -4002, 2, 4095
# Today's farmland counts this many metres around a village, and fields of today smaller than WHOLE square metres count whole.
REACH, WHOLE = 1_500.0, 400_000.0


def code(years) -> np.ndarray:
    """The 12-bit code of each year: up to two years early, never 0, and LAST for today."""
    years = np.asarray(years)
    return np.where(years >= place.NOW, LAST, np.clip((years - FIRST) // STEP, 1, LAST - 1)).astype(np.int32)


def year(codes) -> np.ndarray:
    """The first year of each code, as the map reads it."""
    codes = np.asarray(codes)
    return np.where(codes >= LAST, place.NOW, FIRST + codes * STEP)


def spans(geography: dict, today: list, reach: float = REACH) -> list[tuple[shapely.Geometry, int, int, bool]]:
    """The areas of fields with their first and last years, in the order in which they count, and whether each is drawn."""
    found = []
    farmland = [p for f in today for p in place.polygons(f)]
    tree = shapely.STRtree(farmland)
    for village in geography.get("villages", []):
        distance = village.get("fields", reach)
        standing = [place.year(y) for y, share in village["levels"] if share > 0]
        if distance <= 0 or not standing:
            continue
        middle = shapely.Point(place.spot(village["at"]))
        around = _wandering(middle, distance, village["name"])
        parts = []
        for i in tree.query(middle.buffer(distance * 1.4)):
            part = farmland[i]
            whole = part.area < WHOLE and middle.distance(part.centroid) < distance
            parts.append(part if whole else part.intersection(around))
        found.append((shapely.union_all(parts or [shapely.Polygon()]), min(standing), place.NOW, False))
    for entry in geography.get("fields", []):
        found.append((place.area(entry["area"]), place.year(entry["from"]), place.year(entry["to"]), True))
    return found


def _wandering(middle: shapely.Point, distance: float, name: str) -> shapely.Polygon:
    """A ring around a place whose distance wanders between two thirds and four thirds of `distance`, the same for each name."""
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    turn = np.linspace(0, 2 * np.pi, 180, endpoint=False)
    wave = sum(rng.uniform(-1, 1) * np.cos(k * turn + rng.uniform(0, 2 * np.pi)) / k for k in range(2, 7))
    radius = distance * (1 + wave / np.abs(wave).max() / 3)
    return shapely.Polygon(np.column_stack([middle.x + radius * np.cos(turn), middle.y + radius * np.sin(turn)]))


def write(folder: Path, geography: dict, today: list, reach: float = REACH) -> str:
    """Writes fields.webp beside the city's other pictures and gives its path for the index.

    Each cell's first year and last year (until, not including) are codes of 12 bits: red holds the first one's high 8
    bits, green its low 4 bits and then the last one's high 4 bits, and blue the last one's low 8 bits. All 0 where the
    cell was never farmed. The map reads them in GROUND_FRAGMENT (web/src/city/cityShaders.ts).
    """
    cells = ground.COVER_CELLS
    first, last = np.zeros((cells, cells), np.int32), np.zeros((cells, cells), np.int32)
    drawn = np.zeros((cells, cells), bool)
    for shape, start, end, by_hand in spans(geography, today, reach):
        inside = ground.mask(place.polygons(shape))
        if by_hand:
            # A drawn area counts over today's farmland and over the areas drawn before it.
            first[inside], last[inside] = code(start), code(end)
            drawn |= inside
            continue
        inside &= ~drawn
        fresh = inside & (first == 0)
        first[fresh], last[fresh] = code(start), code(end)
        old = inside & ~fresh
        first[old], last[old] = np.minimum(first[old], code(start)), np.maximum(last[old], code(end))
    pixels = np.dstack([first >> 4, ((first & 15) << 4) | (last >> 8), last & 255]).astype(np.uint8)
    ground._save(folder / "fields.webp", pixels)
    return f"{place.here().id}/fields.webp"


def read(pixels: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The first and last codes of each cell of fields.webp."""
    r, g, b = (pixels[..., i].astype(np.int32) for i in range(3))
    return (r << 4) | (g >> 4), ((g & 15) << 8) | b
