"""Heights and roofs of today's buildings around Trier from the 3D model of Rhineland-Palatinate (LoD2).

One CityGML file per square of 2 km, named after its south-west corner in kilometres of UTM zone 32, with heights above the
sea. The files are 3 GB as text, so each is kept gzipped. Of a building only what the houses of the map need is read: its
outline on the ground, its height, its eaves, its roof and what it is used for.
"""

from __future__ import annotations

import gzip
import pickle
import shutil
import urllib.request
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import numpy as np
import shapely

from atlas.fetch import USER_AGENT, Download, load_lock, raw_path
from atlas.paths import SOURCES_DIR

SOURCE_ID = "lod2-rheinland-pfalz-2026"
CRS = "EPSG:25832"
_BASE = "https://geobasis-rlp.de/data/geb3dlo/current/gml"
# The squares of 2 km that the city's square needs, without those that lie in Luxembourg.
_ABROAD = {316: range(5508, 5520), 318: range(5516, 5520)}
TILES = [(e, n) for e in range(316, 344, 2) for n in range(5500, 5528, 2) if n not in _ABROAD.get(e, ())]
FLAT = {"1000", "3100"}

_BLDG = "{http://www.opengis.net/citygml/building/1.0}"
_GML = "{http://www.opengis.net/gml}"


@dataclass(frozen=True)
class Measured:
    """A building or a part of one, in metres above the ground beside it."""

    outline: shapely.Polygon
    # The highest point of its roof, and the lowest, which is the eaves of a pitched one.
    top: float
    eaves: float
    flat: bool
    # The state's code of its use, such as 31001_1000 for a house to live in.
    use: str


def name(east: int, north: int) -> str:
    return f"LoD2_32_{east}_{north}_2_RP.gml"


def _packed(url: str, target: Path) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=300) as response, target.open("wb") as raw, gzip.GzipFile("", "wb", 6, raw, mtime=0) as out:
        shutil.copyfileobj(response, out, 1 << 20)


DOWNLOADS = [Download(name(e, n) + ".gz", f"{_BASE}/{name(e, n)}", None, write=partial(_packed, f"{_BASE}/{name(e, n)}")) for e, n in TILES]


def _rings(surface: ET.Element) -> Iterator[np.ndarray]:
    for ring in surface.iter(f"{_GML}posList"):
        yield np.array(ring.text.split(), float).reshape(-1, 3)


def _part(thing: ET.Element, use: str) -> Measured | None:
    """A building or a part with walls and a roof of its own."""
    grounds, roofs = [], []
    for bound in thing.findall(f"{_BLDG}boundedBy"):
        for surface in bound:
            if surface.tag == f"{_BLDG}GroundSurface":
                grounds += list(_rings(surface))
            elif surface.tag == f"{_BLDG}RoofSurface":
                roofs += list(_rings(surface))
    if not grounds or not roofs:
        return None
    outline = shapely.make_valid(shapely.union_all([shapely.make_valid(shapely.Polygon(g[:, :2])) for g in grounds]))
    outline = max((p for p in shapely.get_parts(outline) if p.geom_type == "Polygon"), key=lambda p: p.area, default=None)
    if outline is None or outline.area < 4:
        return None
    low = min(g[:, 2].min() for g in grounds)
    heights = np.concatenate([r[:, 2] for r in roofs]) - low
    return Measured(outline, float(heights.max()), float(heights.min()), (thing.findtext(f"{_BLDG}roofType") or "") in FLAT, use)


def read(path: Path) -> list[Measured]:
    """The buildings of one file. A building in several parts comes as its parts."""
    out = []
    with gzip.open(path) as text:
        for _, thing in ET.iterparse(text):
            if thing.tag != f"{_BLDG}Building":
                continue
            use = thing.findtext(f"{_BLDG}function") or ""
            parts = thing.findall(f"{_BLDG}consistsOfBuildingPart/{_BLDG}BuildingPart")
            out += [m for m in (_part(p, p.findtext(f"{_BLDG}function") or use) for p in (parts or [thing])) if m is not None]
            thing.clear()
    return out


def measured(data_dir: Path) -> list[Measured]:
    """Every building of the city's square. Reading takes a minute, so they are kept in data/derived."""
    lock = load_lock(SOURCES_DIR, SOURCE_ID)
    if lock is None:
        raise SystemExit(f"run `atlas fetch {SOURCE_ID}` first")
    kept = data_dir / "derived" / f"{SOURCE_ID}.pickle"
    if not kept.exists():
        paths = [raw_path(data_dir, lock.get(d.name).sha256) for d in DOWNLOADS]
        with ProcessPoolExecutor(16) as pool:
            rows = [r for found in pool.map(read, paths) for r in found]
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_bytes(pickle.dumps(rows))
    return pickle.loads(kept.read_bytes())
