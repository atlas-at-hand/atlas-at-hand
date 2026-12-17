"""Buildings of the Spanish cadastre around Madrid, with the year each was built and the floors of its parts.

The Dirección General del Catastro publishes them as INSPIRE buildings, one zip per municipality, with GML files of the
buildings (`building.gml`: outline, year of construction, use) and of their parts (`buildingpart.gml`: outline and floors
above and below the ground), in ETRS89 / UTM zone 30 north. Quirks are in the source-import skill.
"""

from __future__ import annotations

import zipfile
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree as ET

import numpy as np
import shapely

from atlas.fetch import Download

SOURCE_ID = "catastro-buildings-madrid-2026"
CRS = "EPSG:25830"
_URL = "https://www.catastro.hacienda.gob.es/INSPIRE/Buildings/28/{folder}/A.ES.SDGC.BU.{code}.zip"
# The municipalities whose land lies on the city's ground, by the cadastre's own numbers (not INE's).
MUNICIPALITIES = {
    "28900": "MADRID", "28006": "ALCOBENDAS", "28007": "ALCORCON", "28049": "COSLADA", "28065": "GETAFE", "28074": "LEGANES",
    "28115": "POZUELO DE ALARCON",
}
DOWNLOADS = [Download(f"A.ES.SDGC.BU.{code}.zip", _URL.format(folder=quote(f"{code}-{name}"), code=code), None) for code, name in MUNICIPALITIES.items()]

_GML = "{http://www.opengis.net/gml/3.2}"
_BU = "{http://inspire.jrc.ec.europa.eu/schemas/bu-ext2d/2.0}"
_CORE = "{http://inspire.jrc.ec.europa.eu/schemas/bu-core2d/2.0}"


@dataclass
class Record:
    """A building or a part of one, with its outline in UTM metres."""

    id: str
    shape: shapely.Polygon
    # Year of construction for a building, floors above the ground for a part.
    year: int | None = None
    floors: int | None = None
    use: str = ""
    condition: str = ""


def _rings(element) -> list[shapely.Polygon]:
    out = []
    for surface in element.iter(f"{_GML}PolygonPatch"):
        rings = []
        for ring in surface.iter(f"{_GML}LinearRing"):
            pos = ring.find(f"{_GML}posList")
            values = np.array(pos.text.split(), float).reshape(-1, 2)
            rings.append(values)
        if rings:
            out.append(shapely.Polygon(rings[0], rings[1:]))
    return out


def _shape(element) -> shapely.Geometry | None:
    parts = _rings(element)
    if not parts:
        return None
    shape = shapely.make_valid(shapely.union_all(parts)) if len(parts) > 1 else shapely.make_valid(parts[0])
    return shape


def read(path: Path) -> tuple[list[Record], list[Record]]:
    """The buildings and their parts of one municipality."""
    buildings, parts = [], []
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            if name.endswith(".building.gml"):
                for _, element in ET.iterparse(archive.open(name)):
                    if element.tag != f"{_BU}Building":
                        continue
                    ident = element.get(f"{_GML}id", "")
                    shape = _shape(element)
                    begin = element.find(f".//{_CORE}beginning")
                    year = None
                    if begin is not None and begin.text and begin.text[:4].isdigit():
                        year = int(begin.text[:4])
                    use = element.find(f".//{_BU}currentUse")
                    condition = element.find(f".//{_CORE}conditionOfConstruction")
                    if shape is not None:
                        buildings.append(Record(ident, shape, year=year, use=(use.text or "") if use is not None else "",
                                                condition=(condition.text or "") if condition is not None else ""))
                    element.clear()
            elif name.endswith(".buildingpart.gml"):
                for _, element in ET.iterparse(archive.open(name)):
                    if element.tag != f"{_BU}BuildingPart":
                        continue
                    ident = element.get(f"{_GML}id", "")
                    shape = _shape(element)
                    above = element.find(f".//{_BU}numberOfFloorsAboveGround")
                    floors = int(above.text) if above is not None and above.text and above.text.strip().lstrip("-").isdigit() else None
                    if shape is not None:
                        parts.append(Record(ident, shape, floors=floors))
                    element.clear()
    return buildings, parts
