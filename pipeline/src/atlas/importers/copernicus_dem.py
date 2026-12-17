"""Heights around Istanbul, Athens, Cairo and the six capitals still to come, every second of arc (Copernicus DEM GLO-30).

It is a model of the surface, with roofs and treetops. Quirks are in the source-import skill.
"""

from __future__ import annotations

from atlas.fetch import Download

SOURCE_ID = "copernicus-dem-glo-30"
# Tiles of one degree, named after their south-west corner.
TILES = ("N40_00_E028", "N40_00_E029", "N41_00_E028", "N41_00_E029",  # Istanbul
         "N37_00_E023", "N38_00_E023",  # Athens
         "N29_00_E031", "N30_00_E031",  # Cairo
         "N39_00_E116", "N40_00_E116",  # Beijing
         "N33_00_E044",  # Baghdad
         "N55_00_E037",  # Moscow
         "N28_00_E077",  # Delhi
         "N19_00_W100", "N19_00_W099",  # Mexico City
         "N35_00_E139")  # Tokyo
_NAMES = [f"Copernicus_DSM_COG_10_{t}_00_DEM" for t in TILES]
DOWNLOADS = [Download(f"{n}.tif", f"https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif", None) for n in _NAMES]
CRS = "EPSG:4326"
