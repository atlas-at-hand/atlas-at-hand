"""Today's buildings of Wadi Musa, Umm Sayhoun and the villages around Petra, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that Microsoft's programs drew from satellite pictures,
with the pieces of one house joined (baghdad/modern.py). Hardly any has a year. Hand-drawn outlines give it for the villages of before
1975, and satellites elsewhere (city/built.py). Inside the ruins the programs took rocks and walls for houses, so only outlines with a
name or a use of their own count there.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, dice, number, started
from atlas.importers.osm import Feature

SOURCE_ID = "overture-petra-2026"
# Houses of stone and earth until about this year, then of concrete.
EARTH = 1965
# The highest hotels of Wadi Musa have about this many metres.
HIGHEST = 24.0


def outlines(data_dir: Path, features: list[Feature], taken: set[str], site: BaseGeometry) -> list[today.Outline]:
    rows = baghdad.outlines(data_dir, features, taken, SOURCE_ID)
    shapely.prepare(site)
    return [r for r in rows if not (site.contains(r.middle) and set(r.tags) <= {"building"})]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1985) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    later = Growth(geography["later"], np.random.default_rng(seed), before=60)
    since = [(place.area(e["area"]), e["from"], e.get("share", 0)) for e in geography["since"]]
    out = []
    for row, drawn, usual in zip(rows, seen.tolist(), mean.tolist(), strict=True):
        own = dice(row.name)
        year = started(row.tags, own) or later.year(row.middle) or drawn
        if year < EARTH and own.random() < 0.7:
            # Most old houses of the villages made way for new ones of concrete.
            year = max(drawn, int(own.integers(EARTH, 2015)))
        for area, first, share in since:
            if area.contains(row.middle) and (year < first or share):
                # A village built all at once begins with this share of its houses.
                year = first if own.random() < share else max(year, first + int(own.integers(0, 12)))
        out.append(looks(row, year, usual, own))
    return out


def looks(row: today.Outline, year: int, usual: float, rng: np.random.Generator) -> Building:
    """Houses of plastered or bare concrete and of pale stone under flat roofs, one to four storeys high, and hotels."""
    use, area = row.tags["building"], row.shape.area
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    seed = int(rng.integers(1, 32000))
    height = float(np.clip(round((usual or 5) * rng.uniform(0.8, 1.35) / 3.1), 1, 4)) * 3.1 + 0.6
    if levels and levels < 12:
        height = levels * 3.1 + 0.6
    if tagged and 2 < tagged < 60:
        height = tagged
    height = min(height, HIGHEST)
    if use in CHURCHES:
        return Building(row.shape, "mosque", min(6 + area**0.5 * 0.3, 12), year, place.NOW, seed=seed)
    if use in HALLS or area > 2500:
        return Building(row.shape, "hall", min(height, 9), year, place.NOW, seed=seed)
    if area < 45:
        return Building(row.shape, "farm", rng.uniform(2.4, 3.0), year, place.NOW, seed=seed, paved=False)
    if year < EARTH:
        return Building(row.shape, "mudbrick", rng.uniform(3.0, 4.2), year, place.NOW, seed=seed)
    if use == "hotel" or area > 900:
        return Building(row.shape, "polykatoikia", height, year, place.NOW, seed=seed)
    return Building(row.shape, "villa" if rng.random() < 0.4 else "dusty", min(height, 13), year, place.NOW, seed=seed)
