"""Today's buildings of Palenque's town, its villages and ranches, and what stands at the ruins for the visitors.

Their outlines come from Overture Maps, whose programs drew nearly all of them from satellite pictures (hanoi/modern.py joins
flat ones far from the middle into blocks). Hardly any has a year. Around the main square hand-drawn outlines say how far the
town reached by a few years, and elsewhere satellites say when the ground was built on (city/built.py). In the municipality in 2005 more
than half of the homes had roofs of metal or asbestos sheets and a fifth a slab of concrete, and the drawn houses follow that.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import numpy as np
import shapely

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, dice, number, started
from atlas.importers.osm import Feature

SOURCE_ID = "overture-palenque-2026"
# The smallest outline that is drawn, in square metres, and the first year of a house that still stands.
LEAST, FIRST = 24, 1950
# This share of the homes has a flat roof of concrete.
SLAB = 0.24


def outlines(data_dir: Path, features: list[Feature], taken: set[str], ruins: list, source: str = SOURCE_ID) -> list[today.Outline]:
    """Today's outlines from one of Overture's boxes, without the landmarks' and those on the land of a ruin."""
    landmarks = shapely.STRtree(ruins)
    return [row for row in baghdad.outlines(data_dir, features, taken, source)
            if row.shape.area >= LEAST and not row.tags.get("historic") and not row.tags.get("ruins") and not len(landmarks.query(row.shape, predicate="intersects"))]


def dated(geography: dict) -> Callable[[today.Outline, int, float], Building]:
    """What makes a building from an outline of today, the year that satellites saw it and the mean height of its hectare."""
    later = Growth(geography["later"], np.random.default_rng(1972), before=10)

    def made(row: today.Outline, seen: int, mean: float) -> Building:
        own = dice(row.name)
        year = started(row.tags, own) or max(later.year(row.middle, own) or seen, FIRST)
        # Most houses of the small town of wood and palm leaves made way for others.
        if year < 1985 and own.random() < 0.6:
            year = int(own.integers(1985, 2018))
        kind, height, pitch = looks(row, mean, own)
        building = Building(row.shape, kind, height, min(year, place.NOW - 1), place.NOW, seed=int(own.integers(1, 32000)))
        return roofed(building, pitch) if pitch else building

    return made


def looks(row: today.Outline, usual: float, rng: np.random.Generator) -> tuple[str, float, float]:
    """A kind, a height and the pitch of the roof, 0 for a flat one. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    # The satellites give the town a mean height of 10 metres, more than its houses of one and two storeys can have. So their heights only tell
    # the denser town from the hamlets, and the shares of one, two and three storeys are estimates.
    floors = rng.choice([1, 2, 3], p=[0.5, 0.42, 0.08] if usual > 7 else [0.92, 0.08, 0.0])
    height = float(floors) * 2.9 + 0.3
    if (levels := number(row.tags.get("building:levels"))) and levels < 12:
        height = levels * 2.9 + 0.4
    if (tagged := number(row.tags.get("height"))) and 2 < tagged < 40:
        height = tagged
    if use in CHURCHES:
        return "church", float(min(5 + area**0.5 * 0.25, 14)), 0
    if use in HALLS or area > 700:
        return "hall", float(min(height + 1, 9)), 0
    if rng.random() < SLAB or height > 4:
        return ("painted" if rng.random() < 0.6 else "dusty"), height, 0
    return "jutaku", height, 0.42
