"""The bare ground around Barcelona every 5 metres, from IGN's MDT05 (ign_mdt.py says how it is asked for and read).

Barcelona lies in UTM zone 31, but the service gives all of mainland Spain in zone 30, where the city's ground lies turned by
about three degrees. The 16 squares of 7 kilometres just hold it.
"""

from atlas.importers.ign_mdt import CRS, SIDE, COUNT, STEP, read, squares

SOURCE_ID = "ign-mdt05-barcelona"
WEST, SOUTH = 918_350, 4_580_400
DOWNLOADS = squares(WEST, SOUTH)

__all__ = ["COUNT", "CRS", "DOWNLOADS", "SIDE", "SOURCE_ID", "SOUTH", "STEP", "WEST", "read"]
