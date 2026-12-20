"""PaleoGrIS 1.0 (Leger et al. 2024): the extent of the Greenland ice sheet from 14 to 6.5 ka, and at its largest.

Mendeley Data serves one zip of 2 GB. The atlas needs the polygon shapefiles of the
isochrones and of the Last Glacial Maximum, a few megabytes, so each is taken from
the zip by its bytes alone, as atlas.importers.paleomist does. Quirks are in the
source-import skill.
"""

from __future__ import annotations

from functools import partial
from pathlib import Path

import numpy as np

from atlas.fetch import Download
from atlas.importers.paleomist import Entry, extract, http_range
from atlas.shapefile import polygons

SOURCE_ID = "paleogris-1.0"
ZIP_URL = ("https://data.mendeley.com/public-files/datasets/nh57cz4gys/files/"
           "3d0fc171-6c82-4832-af18-81728fcea050/file_downloaded")
_ROOT = "Supplementary_data/PaleoGrIS_1.0_isochrones/Shapefile_format/"
# Offsets, sizes and CRC-32 from the zip's central directory: a new zip means new numbers.
ENTRIES = [
    Entry(f"{_ROOT}Full_Glacial_max_min_literature_review/maximum_limiting_LGM_extent_polygon.dbf", 1676797440, 48, 115, 0x4381ab0a),
    Entry(f"{_ROOT}Full_Glacial_max_min_literature_review/maximum_limiting_LGM_extent_polygon.prj", 1676797657, 245, 398, 0x3e3b5c8b),
    Entry(f"{_ROOT}Full_Glacial_max_min_literature_review/maximum_limiting_LGM_extent_polygon.shp", 1676798537, 9518, 11036, 0xe734fac7),
    Entry(f"{_ROOT}Full_Glacial_max_min_literature_review/maximum_limiting_LGM_extent_polygon.shx", 1676808224, 58, 108, 0xda382863),
    Entry(f"{_ROOT}Full_Glacial_max_min_literature_review/minimum_limiting_LGM_extent_polygon.dbf", 1676818769, 48, 115, 0xf01856aa),
    Entry(f"{_ROOT}Full_Glacial_max_min_literature_review/minimum_limiting_LGM_extent_polygon.prj", 1676818986, 245, 398, 0x3e3b5c8b),
    Entry(f"{_ROOT}Full_Glacial_max_min_literature_review/minimum_limiting_LGM_extent_polygon.shp", 1676819867, 10883, 12524, 0xce085e46),
    Entry(f"{_ROOT}Full_Glacial_max_min_literature_review/minimum_limiting_LGM_extent_polygon.shx", 1676830919, 58, 108, 0x3ef15c70),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/01_CAREFUL_READ_ME.txt", 1676842762, 610, 1216, 0xdae38401),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/10.5-10.0_ka_merged_polygon.dbf", 1676843670, 48, 115, 0xd1d438f7),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/10.5-10.0_ka_merged_polygon.prj", 1676843869, 245, 398, 0x3e3b5c8b),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/10.5-10.0_ka_merged_polygon.shp", 1676844696, 120314, 145788, 0xc4eb8400),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/10.5-10.0_ka_merged_polygon.shx", 1676965161, 59, 108, 0xd109bea9),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/10-9.5_ka_merged_polygon.dbf", 1676965524, 74, 203, 0x13d0bdea),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/10-9.5_ka_merged_polygon.prj", 1676965746, 245, 398, 0x3e3b5c8b),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/10-9.5_ka_merged_polygon.shp", 1676966566, 594127, 3384468, 0x90966f48),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/10-9.5_ka_merged_polygon.shx", 1677563151, 59, 108, 0x4404c083),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/11.5-11.0_ka_merged_polygon.dbf", 1677563514, 48, 115, 0x589bf2ef),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/11.5-11.0_ka_merged_polygon.prj", 1677563713, 245, 398, 0x3e3b5c8b),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/11.5-11.0_ka_merged_polygon.shp", 1677564539, 94373, 115132, 0xedb81eb1),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/11.5-11.0_ka_merged_polygon.shx", 1677659063, 58, 108, 0xe81d47ef),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/11-10.5_ka_merged_polygon.dbf", 1677659426, 48, 115, 0x6593ed75),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/11-10.5_ka_merged_polygon.prj", 1677659623, 245, 398, 0x3e3b5c8b),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/11-10.5_ka_merged_polygon.shp", 1677660444, 100283, 121644, 0xd0c5bca6),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/11-10.5_ka_merged_polygon.shx", 1677760876, 56, 108, 0x6030c321),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/12-11.5_ka_merged_polygon.dbf", 1677761235, 48, 115, 0x453ed8ce),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/12-11.5_ka_merged_polygon.prj", 1677761432, 245, 398, 0x3e3b5c8b),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/12-11.5_ka_merged_polygon.shp", 1677762253, 81637, 100188, 0x9e8b1bec),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/12-11.5_ka_merged_polygon.shx", 1677844039, 59, 108, 0xa9217177),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/13-12_ka_merged_polygon.dbf", 1677844399, 48, 115, 0x6c3207d9),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/13-12_ka_merged_polygon.prj", 1677844594, 245, 398, 0x3e3b5c8b),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/13-12_ka_merged_polygon.shp", 1677845409, 70053, 86348, 0x676fea25),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/13-12_ka_merged_polygon.shx", 1677915609, 59, 108, 0xd3950a5),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/14-13_ka_merged_polygon.dbf", 1677915967, 48, 115, 0x42d90942),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/14-13_ka_merged_polygon.prj", 1677916162, 245, 398, 0x3e3b5c8b),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/14-13_ka_merged_polygon.shp", 1677916977, 25099, 30668, 0x5771caf6),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/14-13_ka_merged_polygon.shx", 1677942223, 59, 108, 0xc02927e1),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/7.5-7_ka_merged_polygon.dbf", 1677942581, 75, 203, 0xc2d74937),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/7.5-7_ka_merged_polygon.prj", 1677942803, 245, 398, 0x3e3b5c8b),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/7.5-7_ka_merged_polygon.shp", 1677943619, 1439813, 8626520, 0x1e63dbdf),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/7.5-7_ka_merged_polygon.shx", 1679385887, 59, 108, 0xfbf61deb),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/7-6.5_ka_merged_polygon.dbf", 1679386245, 70, 203, 0xc9030163),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/7-6.5_ka_merged_polygon.prj", 1679386462, 245, 398, 0x3e3b5c8b),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/7-6.5_ka_merged_polygon.shp", 1679387278, 1877234, 8766944, 0x3c958f7d),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/7-6.5_ka_merged_polygon.shx", 1681266968, 59, 108, 0x86127958),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/8.5-8_ka_merged_polygon.dbf", 1681267326, 75, 203, 0x8bb20839),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/8.5-8_ka_merged_polygon.prj", 1681267548, 245, 398, 0x3e3b5c8b),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/8.5-8_ka_merged_polygon.shp", 1681268364, 1314892, 7865088, 0x193965c4),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/8.5-8_ka_merged_polygon.shx", 1682585710, 59, 108, 0xa5a28a26),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/8-7.5_ka_merged_polygon.dbf", 1682586068, 76, 203, 0x62de1ab3),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/8-7.5_ka_merged_polygon.prj", 1682586291, 245, 398, 0x3e3b5c8b),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/8-7.5_ka_merged_polygon.shp", 1682587107, 1412805, 8468620, 0x137d0570),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/8-7.5_ka_merged_polygon.shx", 1684002367, 59, 108, 0xb71857af),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/9.5-9_ka_merged_polygon.dbf", 1684002725, 75, 203, 0x30882992),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/9.5-9_ka_merged_polygon.prj", 1684002947, 245, 398, 0x3e3b5c8b),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/9.5-9_ka_merged_polygon.shp", 1684003764, 747397, 4325424, 0xf5853d9b),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/9.5-9_ka_merged_polygon.shx", 1684753617, 59, 108, 0xf6381fac),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/9-8.5_ka_merged_polygon.dbf", 1684753975, 86, 245, 0xa6928518),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/9-8.5_ka_merged_polygon.prj", 1684754208, 245, 398, 0x3e3b5c8b),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/9-8.5_ka_merged_polygon.shp", 1684755025, 820781, 5055696, 0xceef328d),
    Entry(f"{_ROOT}Isochrone_polygon_shapefiles/9-8.5_ka_merged_polygon.shx", 1685578318, 59, 108, 0xe52b878c),
]
# The isochrones by the window of years in their names, in ka before 1950, oldest first. The names
# are not regular: 10.5-10.0 but 8.5-8.
WINDOWS = {
    "14-13": (14, 13), "13-12": (13, 12), "12-11.5": (12, 11.5), "11.5-11.0": (11.5, 11), "11-10.5": (11, 10.5),
    "10.5-10.0": (10.5, 10), "10-9.5": (10, 9.5), "9.5-9": (9.5, 9), "9-8.5": (9, 8.5), "8.5-8": (8.5, 8),
    "8-7.5": (8, 7.5), "7.5-7": (7.5, 7), "7-6.5": (7, 6.5),
}
LGM = ("minimum_limiting_LGM_extent_polygon", "maximum_limiting_LGM_extent_polygon")
# EPSG 3413, NSIDC Sea Ice Polar Stereographic North, as every .prj gives it.
CRS = "EPSG:3413"


def _file(entry: Entry) -> str:
    return entry.name.rsplit("/", 1)[1]


DOWNLOADS = [Download(_file(e), f"{ZIP_URL}#{e.name}", None, write=partial(extract, e, read=partial(http_range, ZIP_URL)))
             for e in ENTRIES]


def window_name(window: str) -> str:
    return f"{window}_ka_merged_polygon"


def read(files: dict[str, Path], name: str) -> list[tuple[np.ndarray, ...]]:
    """The polygons of one layer in metres of EPSG 3413, given the stored path of each file by its name."""
    prj = files[f"{name}.prj"].read_text()
    if "Stereographic" not in prj or "-45" not in prj or "70" not in prj:
        raise ValueError(f"{name}: expected EPSG 3413, not {prj[:80]}")
    return polygons(files[f"{name}.shp"].read_bytes())
