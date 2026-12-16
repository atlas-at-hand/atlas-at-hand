"""Two made-up towns at the places of Rome and Constantinople, small enough to keep in the repository.

Rome:
A flat plain at 20 metres with a river to the west. 49 houses stand from 100 BCE until 500, a Colosseum of its own from
80, and 49 blocks of flats from 1950 on.

Constantinople: the same plain at 10 metres with the sea to the east, which reached 300 metres further until 1500. A
mosque stands from 1470, a lesser one without a name from 1600, and 49 houses from 1550 on won and old land.
"""

import json
from pathlib import Path

import numpy as np
import shapely

from atlas.catalogue import Uncertainty, VectorSet, write_vectors
from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.city.buildings import TILE, Building, roofed, write

LANDMARKS = [
    {"id": "arena", "name": "Great Arena", "earlier": ["First Arena", 200], "at": [place.ROME.lat, place.ROME.lon], "turn": 0, "rank": 1, "evidence": "standing",
     "shape": {"kind": "amphitheatre", "length": 188, "width": 156, "height": 48, "arena": [83, 48], "storeys": 4},
     "phases": [[80, 1349, "whole"], [1349, "now", "ruin"]], "built": "80", "text": "A made-up arena.", "wiki": "Colosseum"},
]


PORT_LANDMARKS = [
    {"id": "mosque", "name": "Harbour Mosque", "at": [place.CONSTANTINOPLE.lat, place.CONSTANTINOPLE.lon], "turn": 318, "rank": 1, "evidence": "standing",
     "shape": {"kind": "mosque", "width": 60, "depth": 55, "height": 21, "dome": 26, "top": 50, "halves": 2, "court": [55, 45],
               "minarets": [{"at": [-33, 27], "height": 70, "galleries": 3}, {"at": [33, 27], "height": 70, "galleries": 3}]},
     "phases": [[1470, "now", "whole"]], "built": "1470", "text": "A made-up mosque.", "wiki": "Mosque"},
]


def houses(kind: str, start: int, end: int, height: float) -> list[Building]:
    """Seven rows of seven, east of the arena."""
    return [roofed(Building(place.rectangle(180 + 26 * column, -80 + 26 * row, 20, 20, 0).normalize().reverse(), kind, height, start, end, seed=row * 7 + column), 0.4)
            for row in range(7) for column in range(7)]


def write_city(root: Path) -> None:
    with place.visit(place.ROME):
        _write_rome(root)
    with place.visit(place.CONSTANTINOPLE):
        _write_constantinople(root)


def _write_rome(root: Path) -> None:
    folder = root / "rome"
    flat = ground.Ground(np.full((64, 64), 20.0), np.full((64, 64), 20.0))
    marks, *_ = landmarks.landmarks(LANDMARKS, [], flat)
    town = [*houses("insula", -99, 500, 12), *houses("flats", 1950, place.NOW, 20)]
    ground.write_heights(folder / "ground.webp", flat.all)
    ground.write_heights(folder / "inner.webp", flat.inner)
    ground.write_land(folder / "land.webp", [shapely.box(-700, -13_000, -500, 13_000)], [], [])
    ground.write_cover(folder / "cover.webp", town, [])
    tiles = write(folder / "tiles", town, np.array([[-200.0, 0, 12, 0, 100, place.NOW]]), flat)
    stage = {"text": "Made up.", "view": {"at": [place.ROME.lat, place.ROME.lon], "height": 900, "tilt": 45, "heading": 0}, "sources": []}
    index = {
        "id": "rome", "name": "Rome", "lat": place.ROME.lat, "lon": place.ROME.lon, "half": place.HALF, "inner": place.INNER, "first_year": -999,
        **{name: f"rome/{file}.webp" for name, file in (("ground", "ground"), ("inner_ground", "inner"), ("cover", "cover"), ("land", "land"))},
        "step": ground.STEP, "low": ground.LOW, "tile": TILE, "tiles": [{**t, "path": f"rome/tiles/{t['path']}"} for t in tiles],
        "landmarks": marks, "lines": [], "lake": {"at": [0, 0], "size": [10, 10], "from": 64, "to": 70}, "park": {"at": [0, 0], "size": [50, 50], "from": 64, "to": 70},
        "ways": [{"from": -99, "to": place.NOW, "width": 6, "surface": "stone", "points": [[150, -300], [150, 300]]}],
        "stages": [{"year": -99, "title": "A first town", **stage}, {"year": 80, "title": "The arena opens", **stage}, {"year": 1950, "title": "Blocks of flats", **stage}],
        "population": [{"year": -99, "low": 100, "high": 200, "kind": "estimate"}, {"year": 1950, "low": 5000, "high": 5000, "kind": "count"}],
        "quarters": [{"name": "Flat Hill", "lat": place.ROME.lat + 0.002, "lon": place.ROME.lon, "z": 20, "kind": "hill", "from": -999, "to": place.NOW}],
        "method": "Made up.", "uncertainty": "Made up.", "attribution": "Made-up city", "sources": [],
    }
    (folder / "index.json").write_text(json.dumps(index, separators=(",", ":")) + "\n")
    write_vectors(root, VectorSet(
        id="rome", layer="cities", title="Rome", source_id="rome", evidence_class="derived_estimate", method="Made up.",
        uncertainty=Uncertainty(state="qualitative", text="Made up."), attribution="Made-up city", citation="Made up.", publishable=True,
        first_year=-999, legend=(), index="rome/index.json"))


def _write_constantinople(root: Path) -> None:
    folder = root / "constantinople"
    sea, before = shapely.box(600, -13_000, 13_000, 13_000), shapely.box(300, -13_000, 13_000, 13_000)
    flat = ground.Ground(*(np.where(ground.centres(half, 256)[0] > 600, 0.0, 10.0) for half in (place.HALF, place.INNER)))
    marks, *_ = landmarks.landmarks(PORT_LANDMARKS, [], flat)
    town = houses("wooden", 1550, place.NOW, 8)
    ground.write_heights(folder / "ground.webp", flat.all)
    ground.write_heights(folder / "inner.webp", flat.inner)
    ground.write_land(folder / "land.webp", [sea], [], [])
    ground.write_shores(folder / "shores-0.webp", [before])
    ground.write_cover(folder / "cover.webp", town, [])
    tiles = write(folder / "tiles", town, np.empty((0, 6)), flat)
    lesser = {"kind": "mosque", "width": 15, "depth": 14, "height": 8, "dome": 10, "top": 15, "halves": 0, "minarets": [{"at": [-8, 7], "height": 28}]}
    stage = {"text": "Made up.", "view": {"at": [place.CONSTANTINOPLE.lat, place.CONSTANTINOPLE.lon], "height": 900, "tilt": 45, "heading": 0}, "sources": []}
    index = {
        "id": "constantinople", "name": "Istanbul", "names": [{"name": "Byzantium", "until": 330}, {"name": "Constantinople", "until": 1930}],
        "lat": place.CONSTANTINOPLE.lat, "lon": place.CONSTANTINOPLE.lon, "half": place.HALF, "inner": place.INNER, "first_year": -999,
        **{name: f"constantinople/{file}.webp" for name, file in (("ground", "ground"), ("inner_ground", "inner"), ("cover", "cover"), ("land", "land"))},
        "sea": True, "shores": [{"until": 1500, "path": "constantinople/shores-0.webp", "channel": 0}],
        "step": ground.STEP, "low": ground.LOW, "tile": TILE, "tiles": [{**t, "path": f"constantinople/tiles/{t['path']}"} for t in tiles],
        "landmarks": marks, "minor": [{"at": [-150, 0, 10], "turn": 331, "shape": lesser, "phases": [{"from": 1600, "to": place.NOW, "look": "whole"}]}],
        "lines": [], "ways": [], "quarters": [],
        "stages": [{"year": 1470, "title": "The mosque opens", **stage}], "population": [{"year": 1470, "low": 100, "high": 200, "kind": "estimate"}],
        "method": "Made up.", "uncertainty": "Made up.", "attribution": "Made-up port", "sources": [],
    }
    (folder / "index.json").write_text(json.dumps(index, separators=(",", ":")) + "\n")
    write_vectors(root, VectorSet(
        id="constantinople", layer="cities", title="Istanbul", source_id="constantinople", evidence_class="derived_estimate", method="Made up.",
        uncertainty=Uncertainty(state="qualitative", text="Made up."), attribution="Made-up port", citation="Made up.", publishable=True,
        first_year=-999, legend=(), index="constantinople/index.json"))
