"""The buildings of Riga in Latvia's cadastre: outlines, years, floors and what their walls are of (State Land Service).

The service puts out the map of each municipality as shapefiles, one folder for each of its groups of parcels, and the register
of the buildings of the whole country as one zip of XML files, one for each municipality. Both change every week under the same
address, so the stored files are the only copies of the day they were fetched. Quirks are in the source-import skill.
"""

from __future__ import annotations

import zipfile
from dataclasses import dataclass
from pathlib import Path
from xml.etree.ElementTree import iterparse

import shapely

from atlas.fetch import Download
from atlas.importers.dams import shapes, table

SOURCE_ID = "vzd-cadastre-riga-2026"
MAP, REGISTER = "0001000_kk_shp.zip", "building.zip"
DATASETS = "https://data.gov.lv/dati/dataset"
DOWNLOADS = [
    Download(MAP, f"{DATASETS}/b28f0eed-73b0-4e44-94e7-b04b11bf0b69/resource/bf88b763-98b8-445d-a51f-b76f45c362c5/download/{MAP}", None),
    Download(REGISTER, f"{DATASETS}/be841486-4af9-4d38-aa14-6502a2ddb517/resource/9fe29b57-07cd-4458-b22c-b0b9f2bc8915/download/{REGISTER}", None),
]
# LKS-2020 / Latvia TM, x to the east and y to the north.
CRS = "EPSG:10306"
# The code of Riga's own municipality, with which its file in the register begins.
RIGA = "0001000"
NAMESPACE = "{http://ivis.eps.gov.lv/XMLSchemas/100007/CadastreRegistry/v1-0}"
WALLS = "Sienas"


@dataclass(frozen=True)
class Entry:
    code: str
    shape: shapely.Geometry
    # The year it was first used, or None where the register has none. Old houses often have a round year.
    year: int | None
    floors: int | None
    # What it is, such as "Dzīvojamā māja", and the number of its main use, such as 1122 for a house of three flats or more.
    name: str
    use: str
    # What its outer walls are of, in the register's words, such as "Ķieģeļu mūris", or an empty text.
    walls: str


def read(folder: Path, register: Path) -> list[Entry]:
    """The buildings above the ground on Riga's map that the register knows."""
    facts = _facts(register)
    out = []
    with zipfile.ZipFile(folder) as archive:
        for name in archive.namelist():
            if not name.endswith("/KKBuilding.shp"):
                continue
            rows = table(archive.read(name.removesuffix("shp") + "dbf"))
            for row, rings in zip(rows, shapes(archive.read(name)), strict=True):
                if known := facts.get(row["CODE"]):
                    out.append(Entry(row["CODE"], shapely.make_valid(shapely.Polygon(rings[0], rings[1:])), *known))
    return out


def _facts(register: Path) -> dict[str, tuple]:
    out = {}
    with zipfile.ZipFile(register) as archive:
        name, = (n for n in archive.namelist() if f"/{RIGA}_" in n and n.endswith(".xml"))
        with archive.open(name) as file:
            for _, item in iterparse(file):
                if item.tag != f"{NAMESPACE}BuildingItemData":
                    continue
                basic = item.find(f"{NAMESPACE}BuildingBasicData")

                def text(tag: str, of=basic) -> str:
                    return (of.findtext(f"{NAMESPACE}{tag}") or "").strip()

                walls = next((" ".join(m.text or "" for m in part.iter(f"{NAMESPACE}MaterialKindName"))
                              for part in item.iter(f"{NAMESPACE}ConstructionDataList") if text("BuildingElementName", part).startswith(WALLS)), "")
                year, floors = text("BuildingExploitYear"), text("BuildingGroundFloors")
                out[text("BuildingCadastreNr")] = (int(year) if year else None, int(floors) if floors else None, text("BuildingName"),
                                                   text("BuildingUseKind/" + NAMESPACE + "BuildingUseKindId"), walls)
                item.clear()
    return out
