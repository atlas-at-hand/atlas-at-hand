"""The bare ground around Seville every 5 metres, from IGN's MDT05 (ign_mdt.py says how it is asked for and read).

The 16 squares of 7 kilometres hold the 26 by 26 kilometres of the city's ground, which in UTM zone 30 lies turned by
nearly two degrees, since Seville is at the zone's western edge.
"""

from atlas.importers.ign_mdt import CRS, SIDE, COUNT, STEP, read, squares

SOURCE_ID = "ign-mdt05-seville"
WEST, SOUTH = 221_100, 4_127_900
DOWNLOADS = squares(WEST, SOUTH)

__all__ = ["COUNT", "CRS", "DOWNLOADS", "SIDE", "SOURCE_ID", "SOUTH", "STEP", "WEST", "read"]
