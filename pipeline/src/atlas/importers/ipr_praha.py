"""The open data of Prague's Institute of Planning and Development (IPR Praha, geoportalpraha.cz): the age of each
building from the oldest map that shows its outline, the floors and roofs of today's buildings, the built-up land of
1840 to 2010, and the roads of the Middle Ages and the 19th century as the institute reconstructs them. Each layer
comes from its open-data hub as GeoJSON in longitude and latitude.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import shapely

from atlas.fetch import Download, SourceLock, raw_path

SOURCE_ID = "ipr-praha-2026"
_HUB = "https://hub.arcgis.com/api/v3/datasets/{}_0/downloads/data?format=geojson&spatialRefId=4326&where=1%3D1"
# The layers by the name the atlas gives them, with their item on the hub.
LAYERS = {
    # Stáří zástavby: the period of the oldest map on which a building's outline shows (obdobi, stav_rok).
    "age": "f2f1606532d1455fbfb5d7ccdbb22495",
    # Podlažnosti: floors to the cornice, floors in all, and the shape of the roof.
    "floors": "669fb3aca4bf4129b252eac8552f6054",
    # Vývoj zástavby v Praze v letech 1840 - 2010: the built-up land in 1840, 1880, 1920, 1950, 1970, 1990 and 2010.
    "growth": "2a02afe23c3b434daec21dea7318d26c",
    # Historické trasy cest: roads of the 11th to the 19th century.
    "roads": "2a7da6765e104063a25bb6adadd957b7",
}
DOWNLOADS = [Download(f"{name}.geojson", _HUB.format(item), None) for name, item in LAYERS.items()]
# The periods of `age` (obdobi): the first and last year in which a building first shows. "9+" and the like are known
# only to be older than the end of a period.
PERIODS = {"11": (None, 1842), "10": (1843, 1875), "9": (1876, 1889), "8": (1890, 1914), "7": (1915, 1924), "6": (1925, 1938),
           "5": (1939, 1953), "4": (1954, 1975), "3": (1976, 1989), "2": (1990, 2001), "1": (2002, 2010), "0": (2011, 2020),
           "9+": (None, 1889), "8+": (None, 1914), "7+": (None, 1924), "6+": (None, 1938), "5+": (None, 1953)}
# Roof shapes of `floors` (strecha).
SLOPED, FLAT, MIXED, DOMED = 1, 3, 4, 5


@dataclass(frozen=True)
class Row:
    """A feature in longitude and latitude, with its fields."""

    shape: shapely.Geometry
    tags: dict


def read(lock: SourceLock, data_dir: Path, name: str) -> Iterator[Row]:
    """Every feature of a layer. Those without a shape are left out."""
    file = lock.get(f"{name}.geojson")
    found = json.loads(raw_path(data_dir, file.sha256).read_bytes())
    if "features" not in found:
        raise ValueError(f"{file.name}: the hub sent {str(found)[:200]}")
    for feature in found["features"]:
        if feature.get("geometry"):
            yield Row(shapely.geometry.shape(feature["geometry"]), feature["properties"])
