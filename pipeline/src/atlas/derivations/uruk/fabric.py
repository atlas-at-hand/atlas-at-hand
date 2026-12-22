"""The houses of Uruk, of the villages around it and of old al-Khidhr before today's, of which nobody knows each, so they are
estimates (city/quarters.py).

The quarters are drawn by hand in content/uruk/geography.yaml, with the share of their lots built on in each year. No quarter of
ordinary houses from the great time of Uruk has been dug, so its houses are of the kind that Ur had later: rooms around a small
court, on narrow lanes that bend (ur/fabric.py builds them for both cities). Under Babylon, the Seleucids and the Parthians
houses were larger. The first two villages were of reeds and mud.
"""

from __future__ import annotations

from shapely.geometry.base import BaseGeometry

from atlas.derivations.city.buildings import Building
from atlas.derivations.city.shores import Waters
from atlas.derivations.ur import fabric as ur

# The years around which many houses gave way to others: the city wall, Sargon's victory, the kings of Ur, the end under
# Samsu-iluna, the city's growth under Assyria, and the Seleucids.
TURNS = (-2900, -2333, -2100, -1737, -690, -305)
# A house that ends within these years leaves a heap for so many years, unless a new one takes its lot.
SACKS = (((-2345, -2315), 0.3, (20, 60)), ((-2030, -1985), 0.5, (20, 60)), ((-1762, -1690), 0.9, (120, 330)), ((130, 330), 0.6, (80, 320)))
# Square metres of a lot, by style.
LOTS = {"hut": 130, "early": 230, "city": 210, "late": 420, "village": 300}
# When farms among the fields began and ended, how many groups there were, and of how many houses. While the city filled its wall, the
# plain around it emptied. In the centuries without a city there were few.
HAMLETS = (((-4900, -4300, -3950, -3600), 45, (2, 6)), ((-3900, -3400, -3000, -2850), 130, (3, 8)), ((-2900, -2500, -2300, -2050), 45, (2, 7)),
           ((-2150, -1950, -1760, -1690), 80, (3, 8)), ((-1400, -1250, -1000, -800), 25, (2, 6)), ((-720, -560, -50, 200), 100, (3, 8)),
           ((200, 300, 500, 700), 15, (2, 5)), ((1700, 1850, 1930, 1960), 70, (2, 7)), ((1880, 1930, 1970, 1995), 90, (3, 7)))


def towns(geography: dict, waters: Waters, closed: BaseGeometry) -> list[Building]:
    """Every quarter of every age, and the heaps and the feet of walls they left."""
    return ur.towns(geography, waters, closed, 2900, turns=TURNS, sacks=SACKS, sizes=LOTS)


def villages(geography: dict, waters: Waters, closed: BaseGeometry) -> list[Building]:
    return ur.villages(geography, waters, closed, 1849)


def farms(valley: BaseGeometry, near: BaseGeometry, waters: Waters) -> list[Building]:
    """Small groups of mud houses among the fields."""
    return ur.farms(valley, near, waters, 31, HAMLETS)
