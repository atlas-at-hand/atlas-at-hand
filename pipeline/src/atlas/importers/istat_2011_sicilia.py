"""When the homes of Sicily were built, per census section (Istat, census of 2011). istat_2011.py reads them."""

from atlas.fetch import Download
from atlas.importers.istat_2011 import _BASE, COUNTS

SOURCE_ID = "istat-census-2011-sicilia"
REGION = 19
BOUNDS = "R19_11_WGS84.zip"
# The table of counts holds every region, and is the same file as Lazio's.
DOWNLOADS = [
    Download(COUNTS, f"{_BASE}/variabili-censuarie/{COUNTS}", None),
    Download(BOUNDS, f"{_BASE}/basi_territoriali/WGS_84_UTM/2011/{BOUNDS}", None),
]
