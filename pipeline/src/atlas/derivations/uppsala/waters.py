"""The bay of the Baltic, later Mälaren's bay Ekoln, and the Fyris in every age, as the land rose out of the sea.

The land around Uppsala rises faster than Stockholm's, by about 5 mm a year against the sea today. Before a year the
water stood `RISE` metres higher against today's ground, and Stockholm's waters.py finds where it reached: every
place lower than that which joins today's lake or river. Mälaren became a lake in the 12th and 13th centuries, and
its level fell with the sea's as its outlets at Stockholm were cut deeper, so the lake follows the same curve (Åse 1980).

The ground model lays Ekoln and the Fyris below Islandsfallet at 0 m, and its land is in heights close to RH2000, so
`RISE` is in practice a height in RH2000, not one above today's lake, which stands at about 0.9 m.
"""

from __future__ import annotations

# How many metres the sea, and later the lake, stood above RH2000 before each year: the shore displacement of the
# Uppsala area. It follows Heijkenskjöld (2001: 10, 6, 4 and 2 m in 0, 800, 1200 and 1600), Risberg (2007: 16 m in
# 1000 BCE and 14 m in 500 BCE for southern Uppland) and Upplandsmuseet's report 2018:14 (the bay past Håga at 15 m in
# the late Bronze Age). Ekman (2017) calculates more, 9.4 m in 550 and 6.1 m in 1050 at Gamla Uppsala, and the curves
# for central and northern Uppland lie 5 metres higher in the Bronze Age.
RISE = ((-1000, 16.5), (-500, 14.0), (0, 10.2), (500, 7.8), (800, 6.6), (1000, 5.8), (1100, 5.2), (1200, 4.4), (1300, 3.6),
        (1400, 3.1), (1500, 2.6), (1600, 2.1), (1700, 1.7), (1800, 1.2), (1850, 1.0), (1900, 0.6), (2000, 0.1), (2026, 0.0))

# The years between which the shore is drawn, each age at the level of its first year. The land rises fast here, so
# the ages are a century or less from the year 0 on, and at the end of one the water stands at most half a metre lower
# than drawn.
AGES = (-1000, -500, -250, 0, 100, 200, 300, 400, 500, 600, 700, 800, 900, 1000, 1050, 1100, 1150, 1200, 1250, 1300, 1350,
        1400, 1450, 1500, 1550, 1600, 1650, 1700, 1750, 1800, 1850)
