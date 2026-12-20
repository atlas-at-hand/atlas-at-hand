"""The bay of the Baltic, later Mälaren's bay Ekoln, and the Fyris in every age, as the land rose out of the sea.

The land around Uppsala rises faster than Stockholm's, by about 5 mm a year against the sea today. Before a year the
water stood `RISE` metres higher against today's ground, and Stockholm's waters.py finds where it reached: every
place lower than that which joins today's lake or river. Mälaren became a lake in the 12th and 13th centuries, and
its level fell with the sea's as its outlets at Stockholm were cut deeper, so the lake follows the same curve.
"""

from __future__ import annotations

# How many metres higher than today the sea, and later the lake, stood against the land before each year: the shore
# displacement of the Uppsala area, after the sources the content cites, about a fifth more than Stockholm's.
RISE = ((-1000, 16.5), (-500, 13.2), (0, 10.2), (500, 7.8), (800, 6.6), (1000, 5.8), (1100, 5.2), (1200, 4.4), (1300, 3.6),
        (1400, 3.1), (1500, 2.6), (1600, 2.1), (1700, 1.7), (1800, 1.2), (1850, 1.0), (1900, 0.6), (2000, 0.1), (2026, 0.0))
