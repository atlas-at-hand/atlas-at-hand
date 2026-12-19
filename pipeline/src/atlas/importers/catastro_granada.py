"""Buildings of the Spanish cadastre in Granada and the 22 municipalities around it whose towns lie on the city's ground
(catastro.py says what the files hold and reads them)."""

from urllib.parse import quote

from atlas.fetch import Download
from atlas.importers.catastro import CRS, read

SOURCE_ID = "catastro-buildings-granada-2026"
_URL = "https://www.catastro.hacienda.gob.es/INSPIRE/Buildings/18/{folder}/A.ES.SDGC.BU.{code}.zip"
# By the cadastre's own numbers (not INE's).
MUNICIPALITIES = {
    "18900": "GRANADA", "18004": "ALBOLOTE", "18012": "ALFACAR", "18015": "ALHENDIN", "18020": "VEGAS DEL GENIL", "18022": "ARMILLA",
    "18023": "ATARFE", "18037": "CAJAR", "18048": "CENES DE LA VEGA", "18058": "CULLAR VEGA", "18064": "CHURRIANA DE LA VEGA",
    "18083": "LAS GABIAS", "18086": "GOJAR", "18103": "HUETOR VEGA", "18113": "JUN", "18128": "MARACENA", "18135": "MONACHIL",
    "18148": "OGIJARES", "18156": "PELIGROS", "18168": "PULIANAS", "18178": "SANTA FE", "18193": "VIZNAR", "18197": "LA ZUBIA",
}
DOWNLOADS = [Download(f"A.ES.SDGC.BU.{code}.zip", _URL.format(folder=quote(f"{code}-{name}"), code=code), None) for code, name in MUNICIPALITIES.items()]

__all__ = ["CRS", "DOWNLOADS", "SOURCE_ID", "read"]
