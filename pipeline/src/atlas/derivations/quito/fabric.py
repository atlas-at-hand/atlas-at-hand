"""The houses of Quito before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Before the Inca the Quitu and Cara peoples lived in farms of round and oblong houses of wattle and thatch, gathered in
hamlets, as around Cusco (cusco/fabric.py makes them). The Inca built compounds around yards; Rumiñahui burned the town
in 1534, and its walls stood until the Spanish built on them. The Spanish town is a grid of blocks laid over the ravines,
of houses of adobe and tiles around patios, whitewashed, as in Cusco. The ravines stay free of houses until each was filled.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.cusco.fabric import LOT, Hamlets, burned, homestead, house, kancha, lanes
from atlas.derivations.mexico_city.fabric import town
from atlas.importers.osm import Feature

# Huayna Cápac's town, the fire of 1534, and the earthquakes of 1755, 1868 and 1987: houses changed with each.
INCA, FIRE = 1490, 1534
TURNS = (INCA, FIRE, 1755, 1868, 1987)


def hamlets(geography: dict) -> Hamlets:
    """Where the farms before the Inca gather: near the streams of the slopes and the valley floor."""
    return Hamlets({"rivers": [{**s, "natural": True} for s in geography["streams"]]})


def ravines(geography: dict, before: int) -> BaseGeometry:
    """The beds of the ravines that were still open in a year, as ground without houses."""
    return shapely.union_all([place.line(r["points"]).buffer(r["width"] / 2, quad_segs=4) for r in geography["ravines"]
                              if place.year(r["filled"]) > before])


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, found_hamlets: Hamlets, seed: int = 1534) -> list[Building]:
    """Every quarter of the geography. `closed` is ground without houses in every age; the ravines are closed until filled."""
    styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
    found = quarters(geography["towns"], lot=LOT)
    closed = shapely.union_all([closed, lanes(features, shapely.union_all([q.area for q in found]))])
    open_beds = [(place.year(r["filled"]), place.line(r["points"]).buffer(r["width"] / 2, quad_segs=4)) for r in geography["ravines"]]
    for _, bed in open_beds:
        shapely.prepare(bed)
    made: list[Building] = []
    compounds: dict[int, shapely.Polygon] = {}

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        style, seed_ = styles[quarter.name], int(rng.integers(1, 32000))
        # A lot in a ravine waits until the ravine is filled.
        for filled, bed in open_beds:
            if start < filled and bed.intersects(shape):
                start = filled + int(rng.integers(2, 20))
        if end - start < 6:
            return Building(shape, "hall", 0, start, start)
        if start < INCA:
            if found_hamlets.holds(shape, start, min(end, FIRE), village=style == "core"):
                made.extend(homestead(shape, start, min(end, FIRE), rng))
        elif start < FIRE:
            end = min(end, FIRE)
            made.extend(kancha(shape, start, end, seed_, rng, fine=style == "core" and rng.random() < 0.3))
            compounds[id(shape)] = shape
        else:
            made.append(house(style, shape, start, end, rng, seed_))
        return Building(shape, "hall", 0, start, start, seed=seed_)

    rng = np.random.default_rng(seed)
    laid_out(found, closed, geography["gardens"], build, turns=TURNS, rng=rng, lot=LOT, block=4200)
    # The burned walls stand for a few years, until the Spanish lots were handed out and built on.
    for shape in compounds.values():
        made.extend(burned(shape, FIRE, FIRE + int(rng.integers(4, 18)), int(rng.integers(1, 32000)), rng))
    return [b for b in made if b.end - b.start >= 4]


def villages(geography: dict, closed: BaseGeometry, found_hamlets: Hamlets, seed: int = 1546) -> list[Building]:
    """The villages of the valley: farmers before the Inca, and the parishes of later times."""
    rng = np.random.default_rng(seed)
    entries = []
    for entry in geography["villages"]:
        ring = town(place.spot(entry["at"]), entry["size"], entry.get("turn", 0), rng)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        entries.append(Quarter(entry["name"], ring, years, np.array([share for _, share in entry["levels"]], float), entry.get("lot", 420)))
    made: list[Building] = []

    def build(_, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        if start < FIRE:
            if found_hamlets.holds(shape, start, min(end, 1560), village=True):
                made.extend(homestead(shape, start, min(end, 1560), rng))
        else:
            made.append(house("village", shape, start, end, rng, int(rng.integers(1, 32000))))
        return Building(shape, "hall", 0, start, start)

    laid_out(entries, closed, [], build, turns=TURNS, rng=rng, lot=LOT, block=1500)
    return [b for b in made if b.end - b.start >= 4]
