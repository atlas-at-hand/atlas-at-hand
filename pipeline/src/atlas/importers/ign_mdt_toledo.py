"""The bare ground around Toledo every 5 metres, from IGN's MDT05 (ign_mdt.py says how it is asked for and read).

The 16 squares of 7 kilometres hold the 26 by 26 kilometres of the city's ground with half a kilometre to spare on
each side.
"""

from atlas.importers.ign_mdt import COUNT, CRS, SIDE, STEP, read, squares

SOURCE_ID = "ign-mdt05-toledo"
WEST, SOUTH = 398_200, 4_398_600
DOWNLOADS = squares(WEST, SOUTH)

__all__ = ["COUNT", "CRS", "DOWNLOADS", "SIDE", "SOURCE_ID", "SOUTH", "STEP", "WEST", "read"]
