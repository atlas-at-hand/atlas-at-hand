"""The German Archaeological Institute's map of ancient Pergamon: every known wall, street and rock cutting, and contour lines.

Its archive holds one GeoPackage per kind of thing, which `read` gives by the number in its name. Lines and areas say in `layer` what
they are: "23_mauern_dick" are the thick outlines of walls, "44_tumulus" the burial mounds. The contours say only how far apart
they are, and carry no heights: derivations/pergamon/relief.py works those out.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
import shapely
from rasterio.warp import transform

from atlas.fetch import Download
from atlas.importers.alpage import Archive, Feature

SOURCE_ID = "pergamon-digital-map-2-2025"
FILE = "pergamon_digital_map_2_2025.zip"
DOWNLOADS = [Download(FILE, "https://repo.dainst.org/dataset/f223d0fb-3623-4751-ac6d-f56ffa3d2d74/resource/"
                            f"5e8ac9d7-61d4-4a84-8c9e-762fd254c8b4/download/{FILE}", None)]
CRS = "EPSG:32635"
LABELS, LINES, POLYGONS, BACKGROUND, CONTOURS = "02_labels_en", "04_lines", "05_polygons", "06_background", "07_contour_lines"


@lru_cache(maxsize=8)
def read(path: Path, layer: str) -> list[Feature]:
    """The features of a layer, in longitude and latitude."""
    found = Archive(path).read(f"pergamon_digital_map_2_2025_{layer}")
    return [Feature(f.tags, shapely.transform(f.shape, _to_globe)) for f in found if not f.shape.is_empty]


def _to_globe(points: np.ndarray) -> np.ndarray:
    lon, lat = transform(CRS, "EPSG:4326", points[:, 0], points[:, 1])
    return np.column_stack([lon, lat])
