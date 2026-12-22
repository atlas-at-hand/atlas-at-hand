"""The sea around Syracuse: today's water, the land won from it, and the canal that made Ortygia an island again."""

from __future__ import annotations

from dataclasses import dataclass

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.shores import Shores, shores, without_specks


@dataclass
class Harbours(Shores):
    """Land won from the sea with its years, and one canal, which was land until it was dug."""

    dug: int
    canal: BaseGeometry

    def before(self, year: int) -> BaseGeometry:
        """The water until a year."""
        today = self.today.difference(self.canal) if self.dug >= year else self.today
        won = [shape for made, shape in self.fills if made >= year]
        return without_specks(shapely.union_all([today, *won]).buffer(5).buffer(-12).buffer(7))

    @property
    def years(self) -> list[int]:
        return sorted({*super().years, self.dug})


def harbours(sea: BaseGeometry, geography: dict) -> Harbours:
    """The water from the map's coast and the hand-drawn canal. The canal was dug through the isthmus, itself won from the sea earlier."""
    spec = geography["canal"]
    canal = place.area(spec["area"]).difference(place.area(spec["island"]))
    water = without_specks(shapely.union_all([sea, canal]).buffer(1).buffer(-1))
    plain = shores(water, geography["fills"])
    first, isthmus = plain.fills[0]
    plain.fills[0] = (first, shapely.union_all([isthmus, canal.intersection(place.area(geography["fills"][0]["area"]))]))
    return Harbours(water, plain.fills, place.year(spec["year"]), canal)
