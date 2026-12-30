"""What stands in a derived city in one year, read back from the files that the map draws: its houses, landmarks and
walls, its streets and its water. All in metres on the city's plane, so call it while visiting the city."""

from __future__ import annotations

import gzip
import json
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path

import numpy as np
import rasterio
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import landmarks, place
from atlas.derivations.city.buildings import STANDS_VERSION, TILE

# Landmarks that people walk through or stand in: courts, squares, theatres, camps. Of a gate or an arch, only the way under it.
OPEN = ("court", "portico", "colonnade", "colonnades", "stadium", "circus", "amphitheatre", "theatre", "steps", "fort", "arch", "gate", "column", "obelisk", "statue")
# How far a house may reach out of the tile that holds its middle.
OVER = 150


@dataclass
class Standing:
    """A derived city, from its folder in a release, in a year (astronomical)."""

    folder: Path
    year: int
    _read: dict[str, list[shapely.Polygon]] = field(default_factory=dict, repr=False)

    @cached_property
    def index(self) -> dict:
        return json.loads((self.folder / "index.json").read_text())

    def _now(self, entry: dict) -> bool:
        return entry["from"] <= self.year < entry["to"]

    def houses(self, box: BaseGeometry) -> list[shapely.Polygon]:
        """The outlines of the houses that touch a box, without their courts."""
        out = []
        for tile in self.index["tiles"]:
            x, y, half = tile["x"], tile["y"], TILE / 2 + OVER
            if self._now(tile) and shapely.box(x - half, y - half, x + half, y + half).intersects(box):
                if tile["path"] not in self._read:
                    self._read[tile["path"]] = self._tile(tile)
                out += [house for house in self._read[tile["path"]] if house.intersects(box)]
        return out

    def _tile(self, tile: dict) -> list[shapely.Polygon]:
        numbers = np.frombuffer(gzip.decompress((self.folder.parent / tile["path"]).read_bytes()), "<i2").astype(int)
        count, at = numbers[1] + 32_768 * numbers[3], 5 if numbers[0] == STANDS_VERSION else 4
        out = []
        for _ in range(count):
            _, corners, courts, *_, start, end = numbers[at:at + 11].tolist()
            sizes = [corners, *numbers[at + 11:at + 11 + courts].tolist()]
            at += 11 + courts
            rings = []
            for size in sizes:
                rings.append(numbers[at:at + 2 * size].reshape(-1, 2) / 10 + (tile["x"], tile["y"]))
                at += 2 * size
            if start <= self.year < end:
                out.append(shapely.Polygon(rings[0], rings[1:]))
        return out

    def landmarks(self) -> list[tuple[str, BaseGeometry, bool]]:
        """The landmarks' names, the land they take, and whether people can walk there."""
        out = []
        for mark in self.index["landmarks"]:
            phase = next((p for p in mark["phases"] if self._now(p)), None)
            if phase is None:
                continue
            x, y, _ = mark["at"]
            rings = [shapely.Polygon(*(lambda first, *rest: (first, rest))(*[[(x + a, y + b) for a, b in ring] for ring in part])) for part in mark.get("outline", [])]
            shape = phase.get("shape", mark["shape"])
            outline = shapely.union_all(rings) if rings else None
            if shape["kind"] == "outline" and outline is None:
                continue
            out.append((mark["name"], landmarks.footprint(shape, phase["look"], x, y, mark["turn"], outline), shape["kind"] in OPEN))
        return out

    def lines(self, *kinds: str) -> list[tuple[shapely.LineString, float]]:
        """Walls, bridges and aqueducts, with their widths."""
        return [(shapely.LineString([p[:2] for p in entry["points"]]), entry["width"]) for entry in self.index["lines"] if entry["kind"] in kinds and self._now(entry)]

    def streets(self) -> list[tuple[shapely.LineString, float]]:
        """The streets with their widths, without the rings of earth that draw bare ground, as in the death strip of Berlin."""
        return [(shapely.LineString(way["points"]), way["width"]) for way in self.index["ways"]
                if self._now(way) and way["surface"] != "rail" and not (way["surface"] == "earth" and way["points"][0] == way["points"][-1])]

    @cached_property
    def _depth(self) -> np.ndarray:
        """The distance into the water of the year, as ground.into writes it."""
        path, channel = self.index["land"], 0
        for shore in self.index.get("shores", []):
            if self.year <= shore["until"]:
                path, channel = shore["path"], shore["channel"]
                break
        with rasterio.open(self.folder.parent / path) as picture:
            return picture.read(channel + 1)

    def wet(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        """Whether places lie in the water of the year."""
        cells = len(self._depth)
        step = 2 * place.HALF / cells
        row, column = ((place.HALF - y) / step).astype(int), ((x + place.HALF) / step).astype(int)
        return self._depth[row.clip(0, cells - 1), column.clip(0, cells - 1)] > 128
