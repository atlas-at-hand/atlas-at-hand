"""The houses of Lahore before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The quarters of content/lahore/geography.yaml fill and empty with the city's fortunes. A house is drawn as Delhi's
of its style and age (delhi/fabric.py): before Akbar the walled city's houses are of the sultans' style.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.fabric import lanes, on_land
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.delhi.fabric import house
from atlas.importers.osm import Feature

# The Mongols sack the city, Timur's army comes, Akbar makes it his capital, Ranjit Singh takes it, the British come, and Partition.
TURNS = (1241, 1398, 1584, 1799, 1849, 1947)
LOT = 240
# Akbar's capital, from which the houses of the Mughal style are drawn.
MUGHAL = 1560
# The walls keep these to their own ground.
WALLED = {"The fort"}
# Suburbs outside the walls, whose edges frayed into the fields and gardens around them.
OPEN = {"Anarkali", "Southern suburbs", "Eastern suburbs", "Mozang suburbs", "Shahdara"}


def towns(geography: dict, features: list[Feature], dry: Dry, closed: BaseGeometry, seed: int = 1584) -> list[Building]:
    """Every town and quarter of the geography. `closed` is ground without houses in every age."""
    styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
    found = quarters(geography["towns"], lot=LOT)
    for quarter in found:
        if quarter.name in OPEN:
            quarter.area = rough(rough(quarter.area, 55, 520), 22, 180)
        elif quarter.name not in WALLED and styles[quarter.name] != "colonial":
            quarter.area = rough(quarter.area, 22, 180)
    old = [q for q in found if styles[q.name] == "mughal" and q.name not in OPEN]
    closed = shapely.union_all([closed, lanes(features, shapely.union_all([q.area for q in old]))])

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        style = styles[quarter.name]
        return house("sultanate" if style == "mughal" and start < MUGHAL else style, shape, start, end, rng)

    houses = laid_out(found, closed, geography["gardens"], build, turns=TURNS, rng=np.random.default_rng(seed), lot=430, block=2600)
    return on_land(houses, dry)
