"""Trees around Aksum: open woods on the hills before the city, few while it was large and again since the 18th century, and the
eucalyptus that people planted from the 1960s on.

K. Butzer found that the hills were probably wooded in part in ancient times, and cut bare as the city needed wood. Nobody mapped a tree
before our time, so all are laid out by chance. The sycamore figs of a few places are named by travellers.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy.ndimage import zoom

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.delhi.trees import dry

GLADE = 160
# Trees in a square kilometre of open woods, by the metres from the town, before anyone cut them.
DENSITY = ((0, 420), (3000, 330), (8000, 120), (20_000, 80))
# When the woods near the city were cut, when they had grown back in part, and when they were cut again.
CUT, REGROWN, AGAIN = (80, 560), (760, 1150), (1480, 1850)


def plant(geography: dict, waters, buildings: list[Building], green: list, streams: list[dict], heights) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1906)
    rng, now, first = trees.rng, place.NOW, place.here().first
    for x, y in _open_woods(rng):
        away = np.hypot(x, y)
        tall = rng.uniform(4, 9)
        if rng.random() < 0.1:
            trees.add(x, y, tall, "round", first, now)
            continue
        # The farther out, the later the wood was cut, and some never was in the ancient city's time.
        cut = int(rng.integers(*CUT) + away * 0.03)
        trees.add(x, y, tall, "round", first, cut)
        if rng.random() < 0.55:
            trees.add(x, y, tall, "round", int(rng.integers(*REGROWN)), int(rng.integers(*AGAIN)))
    # Trees along the streams.
    for way in streams:
        line = shapely.LineString(way["points"])
        near = np.hypot(*line.centroid.coords[0]) < 4000
        for at in np.arange(10, line.length, 38 if near else 110):
            if rng.random() < 0.4:
                p = line.interpolate(at)
                start = first if rng.random() < 0.4 else int(rng.integers(1900, 1990))
                trees.add(p.x + rng.normal(0, 9), p.y + rng.normal(0, 9), rng.uniform(5, 11), "round", start, now)
    # Great sycamore figs, and groves around churches and in the parks of today.
    for g in geography["groves"]:
        x, y = place.spot(g["at"])
        for dx, dy in rng.normal(0, 1, (g["count"], 2)) * (g["reach"] / 2):
            trees.add(x + dx, y + dy, rng.uniform(*g.get("height", (6, 12))), "round", *(place.year(v) for v in g["years"]))
    # Eucalyptus in closed stands on the hills.
    for w in geography["plantations"]:
        shape = place.area(w["area"])
        for x, y in scatter(shape, int(shape.area / w["each"]), rng):
            trees.add(x, y, rng.uniform(8, 17), "round", int(place.year(w["from"]) + rng.integers(0, 20)), now)
    for shape, each in green:
        for x, y in scatter(shape, int(shape.area / each), rng):
            trees.add(x, y, rng.uniform(5, 12), "round", int(rng.integers(1965, 2005)), now)
    # A tree in many yards of today, and a few in those of earlier times.
    for b in buildings:
        chance = 0.22 if b.end == now and b.start > 1900 else 0.05 if b.end - b.start > 40 else 0
        if 14 < b.shape.area < 260 and rng.random() < chance:
            cx, cy = b.shape.centroid.coords[0]
            a, r = rng.uniform(0, 2 * np.pi), np.sqrt(b.shape.area) * 0.6 + rng.uniform(3, 7)
            trees.add(cx + np.cos(a) * r, cy + np.sin(a) * r, rng.uniform(4, 8), "round", b.start, b.end)
    return dry(trees.all(), waters)


def _open_woods(rng: np.random.Generator) -> np.ndarray:
    """Places of trees by chance, in groups with glades between them, closer together near the city, where people look."""
    most = max(d for _, d in DENSITY)
    x, y = rng.uniform(-place.HALF, place.HALF, (2, int(most * (place.HALF / 500) ** 2)))
    here = np.interp(np.hypot(x, y), *zip(*DENSITY, strict=True)) / most
    cells = int(place.HALF * 2 / GLADE)
    clumps = zoom(rng.uniform(0, 1, (cells, cells)), 4, order=1)
    i, j = (np.clip(((v + place.HALF) / (place.HALF * 2) * len(clumps)).astype(int), 0, len(clumps) - 1) for v in (y, x))
    keep = rng.random(len(x)) < here * np.clip(3 * clumps[i, j] - 0.7, 0.05, 1.6)
    return np.column_stack([x[keep], y[keep]])
