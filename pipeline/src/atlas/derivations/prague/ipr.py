"""The open data of IPR Praha on the city's plane (importers/ipr_praha.py).

Reading the two large layers, the age and the floors of today's buildings, takes a minute, so what is read is kept in
data/derived.
"""

from __future__ import annotations

import hashlib
import inspect
import pickle
from collections.abc import Callable
from pathlib import Path

import numpy as np
import shapely

from atlas.derivations import city
from atlas.derivations.city import place
from atlas.importers import ipr_praha


class Ipr:
    def __init__(self, data_dir: Path):
        self.lock = city.lock(ipr_praha.SOURCE_ID)
        self.data_dir = data_dir

    def _kept(self, name: str, layer: str, make: Callable[[], object]) -> object:
        """What `make` makes from a layer, kept in data/derived until the layer or the code of `make` change."""
        key = hashlib.sha256((inspect.getsource(make) + self.lock.get(f"{layer}.geojson").sha256).encode()).hexdigest()[:16]
        kept = self.data_dir / "derived" / f"prague-{name}-{key}.pickle"
        if not kept.exists():
            kept.parent.mkdir(parents=True, exist_ok=True)
            kept.write_bytes(pickle.dumps(make()))
        return pickle.loads(kept.read_bytes())

    def _shapes(self, name: str, fields: tuple[str, ...]) -> tuple[np.ndarray, dict[str, np.ndarray]]:
        """A layer's shapes on the plane, as an array, and arrays of some of its fields."""

        def make() -> tuple[np.ndarray, dict[str, np.ndarray]]:
            window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
            rows = [(shape, row.tags) for row in ipr_praha.read(self.lock, self.data_dir, name)
                    if not (shape := shapely.make_valid(place.plane(row.shape))).is_empty and shape.intersects(window)]
            shapes = np.array([shape for shape, _ in rows], dtype=object)
            return shapes, {f: np.array([tags.get(f) for _, tags in rows], dtype=object) for f in fields}

        return self._kept(name, name, make)

    def ages(self) -> tuple[np.ndarray, np.ndarray]:
        """Today's buildings as the institute draws them, with the first and last year of the period in which each first
        shows on a map. The first is 0 where it shows already on the stable cadastre of 1842."""
        shapes, values = self._shapes("age", ("obdobi",))
        spans = np.array([ipr_praha.PERIODS.get(str(v), (None, 0)) for v in values["obdobi"]], dtype=object)
        return shapes, np.array([[a or 0, b] for a, b in spans], int)

    def floors(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Main parts of today's buildings with their floors up to the cornice, the floors in the roof or stepped back
        above it, and the shape of their roof (ipr_praha.SLOPED and so on)."""
        shapes, values = self._shapes("floors", ("pocet_podlazi", "ustup_stres", "strecha", "podlaz_celk"))
        to_cornice = np.array([int(v or 0) for v in values["pocet_podlazi"]])
        total = np.array([int(v or 0) for v in values["podlaz_celk"]])
        above = np.maximum(np.array([int(v or 0) for v in values["ustup_stres"]]), np.maximum(total - to_cornice, 0))
        roof = np.array([int(v or 0) for v in values["strecha"]])
        return shapes, np.column_stack([to_cornice, above]), roof

    def growth(self) -> dict[int, shapely.Geometry]:
        """The built-up land in each of the institute's years."""
        shapes, values = self._shapes("growth", ("rok",))

        def make() -> dict[int, shapely.Geometry]:
            years = np.array([int(v) for v in values["rok"]])
            return {int(y): shapely.union_all(shapes[years == y]).buffer(0.5).buffer(-0.5) for y in np.unique(years)}

        return self._kept("growth-union", "growth", make)

    def roads(self) -> list[tuple[int, str, shapely.Geometry]]:
        """The old roads with their kind (typ_id) and name."""
        shapes, values = self._shapes("roads", ("typ_id", "nazev"))
        return [(int(k), str(n), s) for s, k, n in zip(shapes, values["typ_id"], values["nazev"], strict=True)]
