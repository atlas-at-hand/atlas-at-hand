"""The open data of the City of Vienna on the city's plane (importers/wien_ogd.py).

Reading the two large layers, today's buildings with their periods and their heights, takes a minute, so they are kept
in data/derived.
"""

from __future__ import annotations

import pickle
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely

from atlas.derivations import city
from atlas.derivations.city import place
from atlas.importers import wien_ogd


@dataclass(frozen=True)
class Feature:
    shape: shapely.Geometry
    tags: dict


class Ogd:
    def __init__(self, data_dir: Path):
        self.lock = city.lock(wien_ogd.SOURCE_ID)
        self.data_dir = data_dir

    def read(self, layer: str) -> list[Feature]:
        window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
        out = []
        for row in wien_ogd.read(self.lock, self.data_dir, layer):
            shape = shapely.make_valid(place.plane(row.shape))
            if shape.intersects(window):
                out.append(Feature(shape, row.tags))
        return out

    def _kept(self, layer: str, fields: tuple[str, ...]) -> tuple[np.ndarray, dict[str, np.ndarray]]:
        files = sorted(f.sha256[:6] for f in self.lock.files if f.name.startswith(f"{layer}-"))
        kept = self.data_dir / "derived" / f"vienna-{layer.lower()}-{''.join(files)[:24]}.pickle"
        if not kept.exists():
            found = self.read(layer)
            shapes = np.array([f.shape for f in found], dtype=object)
            values = {name: np.array([f.tags.get(name) for f in found], dtype=object) for name in fields}
            kept.parent.mkdir(parents=True, exist_ok=True)
            kept.write_bytes(pickle.dumps((shapes, values)))
        return pickle.loads(kept.read_bytes())

    def periods(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Today's buildings as the city's survey draws them, with the first and last year of the period each was
        built in, 0 where it is not known, and the number of its type."""
        shapes, values = self._kept("BAUPERIODEDETAILOGD", ("OBJ_STR", "OBJ_STR2", "BAUTYP"))
        first, last = np.zeros(len(shapes), int), np.zeros(len(shapes), int)
        for i, (fine, coarse) in enumerate(zip(values["OBJ_STR"], values["OBJ_STR2"], strict=True)):
            span = wien_ogd.PERIODS.get(int(fine or 0)) or wien_ogd.COARSE.get(int(coarse or 0)) or wien_ogd.COARSE.get(int(fine or 0))
            if span:
                first[i], last[i] = span[0] or 1200, span[1]
        kind = np.array([int(v or 0) for v in values["BAUTYP"]])
        return shapes, np.column_stack([first, last]), kind

    def heights(self) -> tuple[np.ndarray, np.ndarray]:
        """Buildings and parts of buildings with their height above the ground, in metres."""
        shapes, values = self._kept("FMZKBKMOGD", ("F_KLASSE", "O_KOTE", "T_KOTE"))
        top = np.array([float(v or 0) for v in values["O_KOTE"]])
        foot = np.array([float(v or 0) for v in values["T_KOTE"]])
        # Class 11 is a building and 12 a part of one that stands over others.
        keep = np.isin(values["F_KLASSE"].astype(str), ("11", "12")) & (top > foot)
        return shapes[keep], (top - foot)[keep]
