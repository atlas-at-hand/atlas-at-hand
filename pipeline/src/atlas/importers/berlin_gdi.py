"""The open geodata of the State of Berlin (gdi.berlin.de): today's buildings with their heights and roofs, the age of
the houses of each block, the Wall of 1989 with its strip, and the scanned maps of the historic middle from 1650 to 1986.

The vector layers come from the state's map services as GeoJSON in longitude and latitude, the buildings in pages. The
maps come as pictures of a fixed window in UTM zone 33 (EPSG:25833), one metre to a pixel.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode

import numpy as np
import shapely
from PIL import Image

from atlas.fetch import Download, SourceLock, raw_path

SOURCE_ID = "berlin-geoportal-2026"
_WFS = "https://gdi.berlin.de/services/wfs"
_WMS = "https://gdi.berlin.de/services/wms/staedtebauliche_entwicklung"
# The city's square with a margin, as latitudes and longitudes.
BOX = "52.39,13.19,52.64,13.60,urn:ogc:def:crs:EPSG::4326"
# Layers small enough for one answer: the service, the layer, and the file it goes to.
LAYERS = {
    "gebaeudealter": ("ua_gebaeudealter", "ua_gebaeudealter_baualter"),
    "grenzmauer": ("berlinermauer", "a_grenzmauer"),
    "hinterlandmauer": ("berlinermauer", "b_hinterlandmauer"),
    "politischegrenze": ("berlinermauer", "c_politischegrenze"),
    "grenzstreifen": ("berlinermauer", "d_grenzstreifen"),
}
# The buildings of the 3D model (LoD2) in the box, in pages: 818,475 of them when they were reviewed.
HEIGHTS = ("ua_gebaeudehoehen", "gebaeudehoehen")
HEIGHT_FIELDS = ("gisid", "funktion_txt", "role_txt", "dachart_txt", "hoehe", "geschosse")
PAGE, BUILDINGS = 50_000, 818_475
# The maps of "Städtebauliche Entwicklung Berlins seit 1650 in Karten", each the state of a year, and the window of the
# historic middle that they cover, in metres of EPSG:25833.
MAPS = {1650: "berlin_1650", 1690: "berlin_1690", 1750: "berlin_1750", 1800: "berlin_1800", 1850: "berlin_1850", 1880: "berlin_1880",
        1910: "berlin_1910", 1940: "berlin_1940", 1945: "berlin_1945_gebaeudeschaeden", 1986: "berlin_1986"}
MAP_CRS = "EPSG:25833"
WINDOW = (389806, 5818193, 393062, 5821253)
MAP_SIZE = (WINDOW[2] - WINDOW[0], WINDOW[3] - WINDOW[1])


def _layer(name: str) -> Download:
    service, layer = LAYERS[name]
    query = {"service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeNames": f"{service}:{layer}", "srsName": "EPSG:4326",
             "outputFormat": "application/json"}
    if name == "gebaeudealter":
        query["bbox"] = BOX
    return Download(f"{name}.json", f"{_WFS}/{service}?{urlencode(query)}", None)


def _page(first: int) -> Download:
    service, layer = HEIGHTS
    query = {"service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeNames": f"{service}:{layer}", "srsName": "EPSG:4326",
             "outputFormat": "application/json", "bbox": BOX, "propertyName": ",".join([*HEIGHT_FIELDS, "geom"]), "sortBy": "gisid",
             "count": PAGE, "startIndex": first}
    return Download(f"gebaeudehoehen-{first:07}.json", f"{_WFS}/{service}?{urlencode(query)}", None)


def _map(year: int) -> Download:
    query = {"service": "WMS", "version": "1.3.0", "request": "GetMap", "layers": MAPS[year], "styles": "", "crs": MAP_CRS,
             "bbox": ",".join(map(str, WINDOW)), "width": MAP_SIZE[0], "height": MAP_SIZE[1], "format": "image/png"}
    return Download(f"map-{year}.png", f"{_WMS}?{urlencode(query)}", None)


DOWNLOADS = [*(_layer(name) for name in LAYERS), *(_page(first) for first in range(0, BUILDINGS + PAGE, PAGE)), *(_map(year) for year in MAPS)]


@dataclass(frozen=True)
class Row:
    """A feature in longitude and latitude, with its fields."""

    shape: shapely.Geometry
    tags: dict


def read(lock: SourceLock, data_dir: Path, name: str) -> Iterator[Row]:
    """Every feature of a layer, from one file or from all its pages. Those without a shape are left out."""
    for file in lock.files:
        if file.name != f"{name}.json" and not file.name.startswith(f"{name}-"):
            continue
        found = json.loads(raw_path(data_dir, file.sha256).read_bytes())
        if "features" not in found:
            raise ValueError(f"{file.name}: the server sent {str(found)[:200]}")
        for feature in found["features"]:
            if feature.get("geometry"):
                yield Row(shapely.geometry.shape(feature["geometry"]), feature["properties"])


def picture(lock: SourceLock, data_dir: Path, year: int) -> np.ndarray:
    """The map of a year as rows of red, green and blue from the north-west, one metre to a pixel."""
    with Image.open(raw_path(data_dir, lock.get(f"map-{year}.png").sha256)) as image:
        return np.asarray(image.convert("RGB"))
