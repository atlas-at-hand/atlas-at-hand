"""The old maps of Paris that historians have drawn again in the ALPAGE project, on the plane of the city.

They hold the blocks between the streets in 1300, 1380, 1553, 1652, 1741 and 1791, every plot of land inside the wall
of the Farmers-General from 1810 to 1836 with the houses on it in the inner quarters, the old walls with their towers,
the Seine with its islands, and the streets of Roman Lutetia.
"""

from __future__ import annotations

from functools import cached_property
from pathlib import Path

import numpy as np
import shapely
from rasterio.warp import transform
from shapely.geometry.base import BaseGeometry

from atlas.derivations import city
from atlas.derivations.city import place
from atlas.fetch import raw_path
from atlas.importers import alpage

# What the survey of 1810 to 1836 calls a building.
BUILT = 1
# The land use of 1380 that had houses.
LIVED_IN = {"Zones baties, clos", "Hotels", "Hotels, batiment", "Colleges", "Hopitaux", "Marches, halles, foires", "Edifices religieux, batiment",
            "Edifices royaux et communaux", "Edifices royaux et communaux, batiment"}
# What people dug, most of it with the wall of 1356.
DITCHES = {"Fosses", "Douves", "Fosse", "Canal", "Egout"}
# The boulevards that replaced the military road inside the last wall.
MARSHALS = {f"Boulevard {name}" for name in (
    "Masséna", "Davout", "Mortier", "Sérurier", "Macdonald", "Ney", "Bessières", "Berthier", "Gouvion-Saint-Cyr", "de l'Amiral Bruix", "Lannes",
    "Suchet", "Murat", "du Général Martial Valin", "Victor", "Lefebvre", "Brune", "Jourdan", "Kellermann", "Poniatowski", "Soult")}


def _plane(shape: BaseGeometry) -> BaseGeometry:
    def move(c: np.ndarray) -> np.ndarray:
        lon, lat = transform(alpage.CRS, "EPSG:4326", c[:, 0], c[:, 1])
        return np.column_stack(place.to_plane(lon, lat))

    return shapely.transform(shape, move)


class Survey:
    def __init__(self, data_dir: Path):
        lock = city.lock(alpage.SOURCE_ID)
        self.archive = alpage.Archive(raw_path(data_dir, lock.get(alpage.FILE).sha256))

    def read(self, layer: str) -> list[alpage.Feature]:
        return [alpage.Feature(f.tags, shapely.make_valid(_plane(f.shape))) for f in self.archive.read(layer)]

    def blocks(self, layer: str, field: str | None = None, wanted: set[str] | None = None) -> BaseGeometry:
        """The blocks of a map, or those of one kind."""
        return shapely.union_all([f.shape for f in self.read(layer) if field is None or f.tags[field] in wanted])

    @cached_property
    def grown(self) -> list[tuple[int, BaseGeometry]]:
        """The ground with houses by each of the mapped years, every one holding those before it."""
        towns = [
            (1300, self.blocks("Ilots_1300", "IN_OUT1300", {"dans les murs", "dans les chaines"})),
            (1380, self.blocks("1380_usages_sol", "LEGENDE", LIVED_IN)),
            (1553, self.blocks("Ilots_1553", "typologie_", {"Urbain"})),
            (1652, self.blocks("Ilots_1652", "typologie_", {"Urbain"})),
            (1741, self.blocks("Ilots_1741", "typologie_", {"Urbain"})),
        ]
        out, whole = [], shapely.Polygon()
        for year, shape in towns:
            whole = shapely.union_all([whole, shape.buffer(1.5)])
            out.append((year, whole))
        return out

    def water(self, layer: str, without: set[str] = frozenset()) -> BaseGeometry:
        return shapely.union_all([f.shape for f in self.read(layer) if f.tags.get("NATURE") not in without])

    def chain(self, of: str, start: str) -> BaseGeometry:
        """A wall as the line through its towers and gates, from a gate to whichever is nearest next."""
        marks = [(f.tags["Nom_prin"], np.array(f.shape.centroid.coords[0])) for f in self.read("Tours_portes") if f.tags["enceinte"] == of]
        at = next(i for i, (name, _) in enumerate(marks) if name == start)
        spots, line = [spot for _, spot in marks], []
        while spots:
            here = spots.pop(at)
            line.append(here)
            if not spots:
                break
            away = [float(np.hypot(*(spot - here))) for spot in spots]
            at = int(np.argmin(away))
            # The other bank of the Seine has a wall of its own.
            if away[at] > 330:
                break
        return shapely.LineString(line)

    def strips(self, of: str, kind: str | None = None, longer: float = 25) -> list[BaseGeometry]:
        """The long thin areas of a wall as lines along them."""
        out = []
        for f in self.read("Enceintes"):
            if f.tags["Libelle"] != of or (kind and f.tags["structur_1"] != kind):
                continue
            for part in place.polygons(f.shape):
                ring = np.array(part.exterior.coords)[:-1]
                if part.length / 2 < longer:
                    continue
                away = np.hypot(*(ring[:, None] - ring[None]).transpose(2, 0, 1)) if len(ring) < 3000 else None
                if away is None:
                    continue
                a, b = sorted(np.unravel_index(int(np.argmax(away)), away.shape))
                out.append(shapely.LineString(ring[a:b + 1]).simplify(1.5))
        return out


def ring(features: list, outward: float) -> BaseGeometry:
    """The fortress wall of 1844: the boulevards that run where its inner road was, moved outward."""
    spots = []
    for f in features:
        if f.shape.geom_type == "LineString" and f.tags.get("name") in MARSHALS and f.tags.get("highway"):
            spots.append(shapely.get_coordinates(place.plane(f.shape).segmentize(20)))
    spots = np.concatenate(spots)
    middle = (spots.max(axis=0) + spots.min(axis=0)) / 2
    away = spots - middle
    angle, reach = np.arctan2(away[:, 1], away[:, 0]), np.hypot(*away.T)
    bins = np.round(angle / np.radians(2.5)).astype(int)
    corners = [(a * np.radians(2.5), np.median(reach[bins == a])) for a in np.unique(bins)]
    return shapely.LinearRing([(middle[0] + (r + outward) * np.cos(a), middle[1] + (r + outward) * np.sin(a)) for a, r in corners]).simplify(12)
