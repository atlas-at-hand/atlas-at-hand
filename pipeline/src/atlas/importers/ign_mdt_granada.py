"""The bare ground around Granada every 5 metres, from IGN's MDT05 (ign_mdt.py says how it is asked for and read).

The 16 squares of 7 kilometres hold the 26 by 26 kilometres of the city's ground, from the Vega in the west to the foot
of the Sierra Nevada in the south-east.
"""

from atlas.importers.ign_mdt import CRS, SIDE, COUNT, STEP, read, squares

SOURCE_ID = "ign-mdt05-granada"
WEST, SOUTH = 431_500, 4_101_000
DOWNLOADS = squares(WEST, SOUTH)

__all__ = ["COUNT", "CRS", "DOWNLOADS", "SIDE", "SOURCE_ID", "SOUTH", "STEP", "WEST", "read"]
