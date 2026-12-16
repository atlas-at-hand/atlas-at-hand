"""The bare ground of Paris and around, every 10 metres (RGE ALTI, IGN)."""

from atlas.fetch import Download

SOURCE_ID = "ign-rge-alti-paris"
CRS = "EPSG:2154"
NODATA = -99_999.0
# West, south, east and north, with a margin around the city's plane.
BOX = (638_000, 6_847_500, 666_000, 6_875_500)
STEP = 10
FILE = "paris-ground-10m.tif"
_SIZE = (BOX[2] - BOX[0]) // STEP, (BOX[3] - BOX[1]) // STEP
DOWNLOADS = [Download(FILE, (
    "https://data.geopf.fr/wms-r/wms?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=ELEVATION.ELEVATIONGRIDCOVERAGE.HIGHRES&STYLES="
    f"&CRS={CRS}&BBOX={','.join(map(str, BOX))}&WIDTH={_SIZE[0]}&HEIGHT={_SIZE[1]}&FORMAT=image/geotiff"), None)]
