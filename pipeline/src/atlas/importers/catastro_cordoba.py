"""Buildings of the Spanish cadastre in the municipality of Córdoba, which holds all of the city's ground but its far
corners (catastro.py says what the files hold and reads them)."""

from atlas.fetch import Download
from atlas.importers.catastro import CRS, read

SOURCE_ID = "catastro-buildings-cordoba-2026"
_URL = "https://www.catastro.hacienda.gob.es/INSPIRE/Buildings/14/14900-CORDOBA/A.ES.SDGC.BU.14900.zip"
DOWNLOADS = [Download("A.ES.SDGC.BU.14900.zip", _URL, None)]

__all__ = ["CRS", "DOWNLOADS", "SOURCE_ID", "read"]
