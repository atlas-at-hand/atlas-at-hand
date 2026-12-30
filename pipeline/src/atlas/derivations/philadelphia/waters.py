"""The Delaware, the Schuylkill and the other waters of Philadelphia through time.

Today's outlines are OpenStreetMap's. The city built its wharves out into the Delaware from the 1680s on and filled the
ground behind them, so the river was wider before: `river` in content/philadelphia/geography.yaml says by how much and
until when. Two islands lay in front of the city until the 1890s (`islands`). `canals` has the creeks that were covered,
as lines with their width, and `dug` the reservoirs with the years they held water. London's waters.py reads them.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place, shores
from atlas.derivations.london import waters as london
from atlas.derivations.washington import waters as washington
from atlas.importers.osm import Feature

# The pictures of the water until each of these years: before the city's wharves, before Dock Creek was covered, at the
# end of the 18th century, before Delaware Avenue, before the islands were dredged away, and before Penn's Landing.
AGES = (1700, 1768, 1800, 1840, 1897, 1970)
# What the geography does not name shows from this year on: lakes of the parks and old pits.
OTHERS = 1900
# Points in the Delaware and the tidal Schuylkill, which touch each other.
RIVERS = ((39.9500, -75.1360), (39.9000, -75.1350), (39.9450, -75.1870))
# The Schuylkill above the dam at Fairmount, which OpenStreetMap calls a reservoir. It lies higher than the tide.
POOL = "r8840964"


def tidal(features: list[Feature]) -> BaseGeometry:
    """The Delaware and the Schuylkill below the dam."""
    return washington.rivers(features, RIVERS)


def pool(features: list[Feature]) -> BaseGeometry:
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    return shapely.union_all([shapely.make_valid(place.plane(f.shape)).intersection(window) for f in features if f.id == POOL])


def waters(features: list[Feature], geography: dict, river: BaseGeometry, inland: list[BaseGeometry]) -> shores.Waters:
    """The water of each age, by London's rules, with the covered creeks and without the islands that are gone."""
    dug = [*geography["dug"], *({"name": c["name"], "from": c["from"], "to": c["to"], "area": washington.canal(c)} for c in geography["canals"])]
    found = london.waters(features, {**geography, "dug": dug}, river, inland, AGES, OTHERS)
    islands = [(place.year(i["until"]), place.area(i["area"])) for i in geography["islands"]]
    return shores.Waters(found.today, [(until, shape.difference(shapely.union_all([land for gone, land in islands if gone >= until]))) for until, shape in found.ages])
