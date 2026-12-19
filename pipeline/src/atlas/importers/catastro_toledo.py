"""Buildings of the Spanish cadastre in Toledo and the six municipalities around it whose towns lie on the city's ground
(catastro.py says what the files hold and reads them)."""

from urllib.parse import quote

from atlas.fetch import Download
from atlas.importers.catastro import CRS, read

SOURCE_ID = "catastro-buildings-toledo-2026"
_URL = "https://www.catastro.hacienda.gob.es/INSPIRE/Buildings/45/{folder}/A.ES.SDGC.BU.{code}.zip"
# By the cadastre's own numbers (not INE's).
MUNICIPALITIES = {
    "45900": "TOLEDO", "45016": "ARGES", "45019": "BARGAS", "45023": "BURGUILLOS DE TOLEDO", "45052": "COBISA", "45108": "NAMBROCA",
    "45123": "OLIAS DEL REY",
}
DOWNLOADS = [Download(f"A.ES.SDGC.BU.{code}.zip", _URL.format(folder=quote(f"{code}-{name}"), code=code), None) for code, name in MUNICIPALITIES.items()]

__all__ = ["CRS", "DOWNLOADS", "SOURCE_ID", "read"]
