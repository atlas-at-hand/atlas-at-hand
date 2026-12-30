"""The water around Barcelona in every age: the sea before land was won from it, the lagoon of the Cagalell between the town
and Montjuïc, and the Llobregat, whose mouth moved south in 2004, all drawn by hand in content/barcelona/geography.yaml."""

from __future__ import annotations

from dataclasses import dataclass, field

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place, shores


@dataclass
class Waters(shores.Shores):
    """Shores whose basins and river mouth were dug: today's water that was land until a year."""

    dug: list[tuple[int, BaseGeometry]] = field(default_factory=list)

    def before(self, year: int) -> BaseGeometry:
        dry = [shape for made, shape in self.dug if made >= year]
        won = [shape for made, shape in self.fills if made >= year]
        water = shapely.union_all([self.today.difference(shapely.union_all(dry)) if dry else self.today, *won])
        # Round the corners of the hand-drawn areas a little.
        return shores.without_specks(water.buffer(5).buffer(-12).buffer(7))

    @property
    def years(self) -> list[int]:
        return sorted({made for made, _ in [*self.fills, *self.dug]})


def waters(today: BaseGeometry, geography: dict) -> Waters:
    """`today` holds the sea and the rivers. The lagoon and the old mouth were water inland until a year, like the land won from the sea."""
    inland = [{"year": e["until"], "area": e["area"]} for e in [*geography["lagoon"], geography["old_mouth"]]]
    known = shores.shores(today, [*geography["fills"], *inland])
    return Waters(known.today, known.fills, [(place.year(e["until"]), place.area(e["area"]).intersection(today)) for e in geography["dug"]])
