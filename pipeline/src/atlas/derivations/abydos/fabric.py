"""The houses of Abydos, of the town of Wah-Sut, of el-Balyana and of the villages before today's, of which nobody knows each, so they are estimates.

Memphis' module lays them out (memphis/fabric.py), since both towns lived for thousands of years in houses of mud brick. Here are only the years in which the
houses of Abydos changed, and what was left of the quarters that people left.
"""

from __future__ import annotations

from dataclasses import replace

from shapely.geometry.base import BaseGeometry

from atlas.derivations.amarna.fabric import PLAIN
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.shores import Waters
from atlas.derivations.memphis import fabric as memphis

villages = memphis.villages

# The first kings, the pyramids, the end of the Old Kingdom, Senusret III, Ahmose, Seti I, the end of the New Kingdom, the last pharaohs, Alexander, the
# Romans, the monks, the Arabs, Muhammad Ali: houses changed with each.
TURNS = (-3080, -2590, -2180, -1850, -1540, -1290, -1070, -664, -332, -30, 380, 641, 1820)
# Houses that ended in these years left a heap, for this many years. Those of Abydos stood high until farmers dug them away as earth for their fields in the 19th century.
HEAPS = {"Abdju, the town of Osiris": ((-2200, 1150), 0.5, (250, 1100)), "The lower town of Abydos": ((300, 1150), 0.5, (250, 900)),
         "Houses on the ridge by the desert way": ((300, 760), 0.4, (200, 800)), "Wah-Sut, the town of Senusret III": ((-1750, -1150), 0.7, (300, 1500)),
         "Houses by the pyramid of Ahmose": ((-1450, -1050), 0.6, (300, 1200)), "Houses in Seti's precinct": ((300, 1250), 0.4, (200, 600))}
# Groups of huts among the fields: from and until when, how many groups, and how many houses in each.
HAMLETS = (((-3950, -3500, -3000, -2700), 70, (3, 8)), ((-3000, -2700, -2100, -1800), 130, (3, 8)), ((-2000, -1700, -1100, -700), 170, (3, 9)), ((-750, -400, 100, 400), 190, (3, 9)),
           ((100, 400, 700, 1000), 150, (3, 8)), ((900, 1300, 1500, 1800), 170, (3, 8)), ((1600, 1880, 1940, 1990), 280, (3, 9)))


def towns(geography: dict, waters: Waters, closed: BaseGeometry) -> list[Building]:
    houses = memphis.towns(geography, waters, closed, seed=1859, turns=TURNS, left=HEAPS)
    # Grass grows on Memphis' heaps in the valley, and nothing on these at the edge of the desert.
    return [replace(b, kind=PLAIN) if b.kind == "ruin" else b for b in houses]


def farms(valley: BaseGeometry, near: BaseGeometry, waters: Waters) -> list[Building]:
    return memphis.farms(valley, near, waters, seed=26, groups=HAMLETS)
