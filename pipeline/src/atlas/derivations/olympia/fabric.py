"""The houses of Olympia before today's: the village of the Christians among the ruins, and Drouva on its hill. Nobody knows each house, so they are estimates."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.quarters import laid_out, quarters
from atlas.derivations.city.quarters import farms as country
from atlas.derivations.mycenae.fabric import villages

# Houses were built anew after the earthquake of about 551.
TURNS = (551, 1825)


def towns(geography: dict, taken: shapely.Geometry, seed: int = 1766) -> list[Building]:
    """The two villages. `taken` is the land of the ruins and the ways between them."""
    rng = np.random.default_rng(seed)
    out = []
    for quarter, entry in zip(quarters(geography["towns"]), geography["towns"], strict=True):
        build = lambda q, shape, start, end, rng, style=entry["style"]: house(style, shape, start, end, rng)  # noqa: E731
        out += laid_out([quarter], taken, [], build, turns=TURNS, rng=rng, lot=entry["lot"], block=900, lasts=(50, 110) if entry["style"] == "christian" else (90, 200), gap=3.0)
    return out


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    if style == "christian":
        # Small houses of field stone, brick and clay between the ruins.
        own = Building(shapely.affinity.scale(shape, 0.72, 0.72), "house" if rng.random() < 0.5 else "mudbrick", rng.uniform(2.6, 3.8), start, end, seed=seed, paved=False)
    else:
        own = Building(shapely.affinity.scale(shape, 0.5, 0.5), "medieval" if rng.random() < 0.6 else "house", rng.uniform(2.8, 5.2), start, end, seed=seed, paved=False)
    return roofed(own, 0.38)


def farms(water: shapely.Geometry, near: shapely.Geometry, geography: dict) -> list[Building]:
    return country(water, near, tuple((tuple(place.year(y) for y in years), count, tuple(size)) for years, count, size in geography["farms"]))


__all__ = ["farms", "house", "towns", "villages"]
