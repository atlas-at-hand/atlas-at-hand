"""The bare ground of Lyon and around, every 10 metres (RGE ALTI, IGN), in the same form as that of Paris (ign_ground.py)."""

from atlas.fetch import Download
from atlas.importers.ign_ground import NODATA, STEP

__all__ = ["DOWNLOADS", "FILE", "NODATA", "SOURCE_ID", "STEP"]

SOURCE_ID = "ign-rge-alti-lyon"
# West, south, east and north, with a margin around the city's plane.
BOX = (828_400, 6_505_250, 856_400, 6_533_250)
FILE = "lyon-ground-10m.tif"
_SIZE = (BOX[2] - BOX[0]) // STEP, (BOX[3] - BOX[1]) // STEP
DOWNLOADS = [Download(FILE, (
    "https://data.geopf.fr/wms-r/wms?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=ELEVATION.ELEVATIONGRIDCOVERAGE.HIGHRES&STYLES="
    f"&CRS=EPSG:2154&BBOX={','.join(map(str, BOX))}&WIDTH={_SIZE[0]}&HEIGHT={_SIZE[1]}&FORMAT=image/geotiff"), None)]
