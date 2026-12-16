"""A made-up town at Rome's place, small enough to keep in the repository.

A flat plain at 20 metres with a river to the west. 49 houses stand from 100 BCE until 500, a Colosseum of its own from
80, and 49 blocks of flats from 1950 on.
"""

import json
from pathlib import Path

import numpy as np
import shapely

from atlas.catalogue import Uncertainty, VectorSet, write_vectors
from atlas.derivations.rome import ground, landmarks, place
from atlas.derivations.rome.buildings import TILE, Building, roofed, write

LANDMARKS = [
    {"id": "arena", "name": "Great Arena", "earlier": ["First Arena", 200], "at": [place.LAT, place.LON], "turn": 0, "rank": 1, "evidence": "standing",
     "shape": {"kind": "amphitheatre", "length": 188, "width": 156, "height": 48, "arena": [83, 48], "storeys": 4},
     "phases": [[80, 1349, "whole"], [1349, "now", "ruin"]], "built": "80", "text": "A made-up arena.", "wiki": "Colosseum"},
]


def houses(kind: str, start: int, end: int, height: float) -> list[Building]:
    """Seven rows of seven, east of the arena."""
    return [roofed(Building(place.rectangle(180 + 26 * column, -80 + 26 * row, 20, 20, 0).normalize().reverse(), kind, height, start, end, seed=row * 7 + column), 0.4)
            for row in range(7) for column in range(7)]


def write_city(root: Path) -> None:
    folder = root / "rome"
    flat = ground.Ground(np.full((64, 64), 20.0), np.full((64, 64), 20.0))
    marks, taken, _ = landmarks.landmarks(LANDMARKS, [], flat)
    town = [*houses("insula", -99, 500, 12), *houses("flats", 1950, place.NOW, 20)]
    ground.write_heights(folder / "ground.webp", flat.all)
    ground.write_heights(folder / "inner.webp", flat.inner)
    ground.write_land(folder / "land.webp", [shapely.box(-700, -13_000, -500, 13_000)], [], [])
    ground.write_cover(folder / "cover.webp", town, [])
    tiles = write(folder / "tiles", town, np.array([[-200.0, 0, 12, 0, 100, place.NOW]]), flat)
    stage = {"text": "Made up.", "view": {"at": [place.LAT, place.LON], "height": 900, "tilt": 45, "heading": 0}, "sources": []}
    index = {
        "id": "rome", "name": "Rome", "lat": place.LAT, "lon": place.LON, "half": place.HALF, "inner": place.INNER, "first_year": -999,
        **{name: f"rome/{file}.webp" for name, file in (("ground", "ground"), ("inner_ground", "inner"), ("cover", "cover"), ("land", "land"))},
        "step": ground.STEP, "low": ground.LOW, "tile": TILE, "tiles": [{**t, "path": f"rome/tiles/{t['path']}"} for t in tiles],
        "landmarks": marks, "lines": [], "lake": {"at": [0, 0], "size": [10, 10], "from": 64, "to": 70}, "park": {"at": [0, 0], "size": [50, 50], "from": 64, "to": 70},
        "ways": [{"from": -99, "to": place.NOW, "width": 6, "surface": "stone", "points": [[150, -300], [150, 300]]}],
        "stages": [{"year": -99, "title": "A first town", **stage}, {"year": 80, "title": "The arena opens", **stage}, {"year": 1950, "title": "Blocks of flats", **stage}],
        "population": [{"year": -99, "low": 100, "high": 200, "kind": "estimate"}, {"year": 1950, "low": 5000, "high": 5000, "kind": "count"}],
        "quarters": [{"name": "Flat Hill", "lat": place.LAT + 0.002, "lon": place.LON, "z": 20, "kind": "hill", "from": -999, "to": place.NOW}],
        "method": "Made up.", "uncertainty": "Made up.", "attribution": "Made-up city", "sources": [],
    }
    (folder / "index.json").write_text(json.dumps(index, separators=(",", ":")) + "\n")
    write_vectors(root, VectorSet(
        id="rome", layer="cities", title="Rome", source_id="rome", evidence_class="derived_estimate", method="Made up.",
        uncertainty=Uncertainty(state="qualitative", text="Made up."), attribution="Made-up city", citation="Made up.", publishable=True,
        first_year=-999, legend=(), index="rome/index.json"))
