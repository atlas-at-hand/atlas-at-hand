"""Trees around Great Zimbabwe: the open woods of msasa and other trees of the plateau, thinner while the city stood.

Nobody mapped the woods of earlier times, so they are laid out by chance in groups. Near the city they were cut for poles and
firewood while it was large, and grew back after people left. South of the hill, where today's villages lie, most were cut again in the 20th
century. OpenStreetMap's only green area here is the monument's ground, a line on a map and no edge of a wood, so it is not used. The years of each group are estimates.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy.ndimage import zoom
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting
from atlas.derivations.delhi.trees import dry

# Metres between the glades of the woods.
GLADE = 130
# Trees in a square kilometre of the open woods, by the metres from the ruins.
DENSITY = ((0, 1400), (1500, 1300), (2500, 700), (4000, 220), (8000, 90), (20_000, 70))
# When the woods near the city were cut, and when they had grown back.
CUT, REGROWN = (1080, 1330), (1520, 1720)
# When the woods among the villages of the south were thinned out for fields.
CLEARED = (1900, 1985)


def plant(geography: dict, waters, buildings: list[Building], beds: BaseGeometry, walled: BaseGeometry) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1350)
    rng = trees.rng
    now, first = place.NOW, place.here().first
    hill, reserve = place.area(geography["hill"]), place.area(geography["site"])
    x, y = _open_woods(rng)
    away = np.hypot(x - 450, y + 2300)
    free = ~shapely.contains_xy(walled, x, y)
    wooded, kept = shapely.contains_xy(hill, x, y), shapely.contains_xy(reserve, x, y)
    # Fewer trees were left the nearer they stood to the city.
    felled = ~wooded & (rng.random(len(x)) < np.clip(1.15 - away / 6000, 0, 0.93))
    # The villages of the south left a tree here and there.
    thinned = ~kept & (y < 2500) & (rng.random(len(x)) < 0.72)
    for i in np.flatnonzero(free):
        spans = [(first, int(rng.integers(*CUT)) if felled[i] else now)]
        if felled[i]:
            spans.append((int(rng.integers(*REGROWN)), now))
        if thinned[i]:
            gone = int(rng.integers(*CLEARED))
            spans = [(a, min(b, gone)) for a, b in spans if a < gone - 20]
        tall = rng.uniform(5, 11)
        for a, b in spans:
            if b - a > 30:
                trees.add(x[i], y[i], tall, "round", a, b)
    # A line of thicker trees along the rivers.
    for line in shapely.get_parts(beds.boundary):
        for at in np.arange(0, line.length, 45):
            if rng.random() < 0.7:
                p = line.interpolate(at)
                trees.add(p.x + rng.normal(0, 10), p.y + rng.normal(0, 10), rng.uniform(7, 14), "round", first, now)
    # Aloes and candelabra trees grew on the ruins after people left, until the walls were cleared.
    for x, y in (place.spot(p) for p in geography["overgrown"]["at"]):
        for dx, dy in rng.normal(0, 16, (14, 2)):
            trees.add(x + dx, y + dy, rng.uniform(4, 9), "round", *(place.year(v) for v in geography["overgrown"]["years"]))
    # Fruit trees by the houses of today.
    for b in buildings:
        if b.end == now and b.start > 1930 and 30 < b.shape.area < 200 and rng.random() < 0.3:
            cx, cy = b.shape.centroid.coords[0]
            a, r = rng.uniform(0, 2 * np.pi), rng.uniform(9, 18)
            trees.add(cx + np.cos(a) * r, cy + np.sin(a) * r, rng.uniform(4, 8), "round", b.start, now)
    return dry(trees.all(), waters)


def _open_woods(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Places of trees by chance, in groups with glades between them, and closer together near the ruins, where people look."""
    most = max(d for _, d in DENSITY)
    x, y = rng.uniform(-place.HALF, place.HALF, (2, int(most * (place.HALF / 500) ** 2)))
    here = np.interp(np.hypot(x - 450, y + 2300), *zip(*DENSITY, strict=True)) / most
    cells = int(place.HALF * 2 / GLADE)
    clumps = zoom(rng.uniform(0, 1, (cells, cells)), 4, order=1)
    i, j = (np.clip(((v + place.HALF) / (place.HALF * 2) * len(clumps)).astype(int), 0, len(clumps) - 1) for v in (y, x))
    keep = rng.random(len(x)) < here * np.clip(3 * clumps[i, j] - 0.7, 0.05, 1.6)
    return x[keep], y[keep]
