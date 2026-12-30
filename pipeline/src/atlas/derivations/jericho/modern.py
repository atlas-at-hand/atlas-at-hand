"""Today's houses of Jericho, its camps and the settlements around it, with the years they were built.

Their outlines come from Overture Maps, as Baghdad's do (baghdad/modern.py). The town of the 1940s, the camps of 1948 and the settlements are drawn
by hand (`later` and `dated` in content/jericho/geography.yaml). Elsewhere a house takes its year from the growth of the built-up ground, which
satellites have seen since 1975, and its height from the mean of its hectare.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, dice, number, started
from atlas.importers.osm import Feature

SOURCE_ID = "overture-jericho-2026"
# This share of the houses of the old town still stands. The others were built anew, most often about the middle year.
KEPT, REBUILT = 0.35, (1952, 1996, 2022)


def outlines(data_dir: Path, features: list[Feature], taken: set[str], geography: dict) -> list[today.Outline]:
    """Overture's outlines but those inside the ruins, where the maps and the programs took old walls and sheds of the diggers for houses."""
    sites = shapely.union_all([place.area(points) for points in geography["sites"]])
    shapely.prepare(sites)
    return [r for r in baghdad.outlines(data_dir, features, taken, SOURCE_ID) if not sites.contains(r.middle)]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1922) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    first = Growth(geography["later"], np.random.default_rng(seed), before=20)
    dated = [(shapely.prepared.prep(place.area(d["area"])), d) for d in geography["dated"]]
    out = []
    for row, year, usual in zip(rows, seen.tolist(), mean.tolist(), strict=True):
        own = dice(row.name)
        early = first.year(row.middle)
        here = next((d for shape, d in dated if shape.contains(row.middle)), None)
        if known := started(row.tags, own):
            year = known
        elif here:
            # Nothing in a settlement or a camp is older than the place itself.
            year = max(year, here["from"] + int(own.integers(0, here.get("within", 12))))
        elif early:
            year = early if own.random() < KEPT else int(own.triangular(*REBUILT))
        else:
            # Beyond the town of the Mandate there were next to no houses before the 1950s.
            year = max(year, 1950 + int(own.integers(0, 25)))
        kind, height = looks(row, year, usual, here["style"] if here else None, own)
        out.append(Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000))))
    return out


def looks(row: today.Outline, year: int, usual: float, style: str | None, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    # Hardly any house has more than four floors.
    height = float(np.clip(round((usual or 4.0) * rng.uniform(0.8, 1.4) / 3.1), 1, 4)) * 3.1 + 0.6
    if area < 90:
        height = min(height, 3.7 if style == "camp" else 6.8)
    if (levels := number(row.tags.get("building:levels"))) and levels < 20:
        height = levels * 3.1 + 0.6
    if use in CHURCHES:
        return "church", min(6 + area**0.5 * 0.3, 15)
    if use in HALLS or area > 900 and height < 8:
        return "hall", float(np.clip(height, 4.0, 9))
    if style == "settlement":
        return ("villa" if use in HOUSES or rng.random() < 0.7 else "flats"), min(height, 7.4)
    if style == "camp":
        return ("mudbrick" if year < 1960 and rng.random() < 0.4 else "dusty"), min(height, 10)
    if year < 1948:
        return ("mudbrick" if rng.random() < 0.55 else "khedival"), min(height, 6.8)
    return ("villa" if area > 130 and rng.random() < 0.4 else "dusty" if rng.random() < 0.55 else "polykatoikia"), height
