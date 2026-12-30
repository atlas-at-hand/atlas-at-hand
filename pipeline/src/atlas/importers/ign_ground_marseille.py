"""The bare ground of Marseille and around, every 10 metres (RGE ALTI, IGN), in the same form as that of Paris (ign_ground.py)."""

from atlas.fetch import Download
from atlas.importers.ign_ground import CRS, NODATA, STEP

__all__ = ["CRS", "DOWNLOADS", "FILE", "NODATA", "SOURCE_ID", "STEP"]

SOURCE_ID = "ign-rge-alti-marseille"
# West, south, east and north, with a margin around the city's plane.
BOX = (878_900, 6_232_900, 906_900, 6_260_900)
FILE = "marseille-ground-10m.tif"
_SIZE = (BOX[2] - BOX[0]) // STEP, (BOX[3] - BOX[1]) // STEP
DOWNLOADS = [Download(FILE, (
    "https://data.geopf.fr/wms-r/wms?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=ELEVATION.ELEVATIONGRIDCOVERAGE.HIGHRES&STYLES="
    f"&CRS={CRS}&BBOX={','.join(map(str, BOX))}&WIDTH={_SIZE[0]}&HEIGHT={_SIZE[1]}&FORMAT=image/geotiff"), None)]
