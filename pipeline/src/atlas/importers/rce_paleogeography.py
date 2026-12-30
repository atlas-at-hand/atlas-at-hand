"""The palaeogeographic maps of the Netherlands: the landscape at 13 dates from 9000 BCE to 2000, by the national heritage
agency (RCE), TNO and Deltares, from the Atlas of the Holocene Netherlands of Vos and others.

Each file has areas with a class (`legenda`), such as `buitenwater` for the sea and the tidal rivers. `watercourses.json` has
the rivers of 12 of the dates as lines without names. All are in the Dutch grid (EPSG:28992), in metres.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import shapely
from rasterio.warp import transform

from atlas.fetch import Download

SOURCE_ID = "rce-paleogeography-2.1"
CRS = "EPSG:28992"
# The name of each map in the service, with its astronomical year.
YEARS = {"9000vc": -8999, "5500vc": -5499, "3850vc": -3849, "2750vc": -2749, "1500vc": -1499, "500vc": -499, "250vc": -249,
         "100nc": 100, "800nc": 800, "1250nc": 1250, "1500nc": 1500, "1850nc": 1850, "2000nc": 2000}
SERVICE = "https://services.rce.geovoorziening.nl/paleogeografischekaarten/wfs?service=WFS&version=2.0.0&request=GetFeature&outputFormat=application/json&srsName=EPSG:28992&typeNames=paleogeografischekaarten:"
WATERCOURSES = "watercourses.json"
# Every layer of watercourses holds those of all dates.
DOWNLOADS = [*(Download(f"{name}.json", f"{SERVICE}paleogeografie{name}", None) for name in YEARS),
             Download(WATERCOURSES, f"{SERVICE}paleogeografie_waterlopen_1850nc", None)]

# The sea with its tidal flats, which are under water at each high tide, and lakes and wide rivers.
WATER = ("buitenwater", "getijdenzone", "wad", "geul", "binnenwater")
# Beds of lakes that were pumped dry.
DRAINED = ("droogmakerij",)

# West, south, east and north of the maps, in metres. Beyond them in the west and north lies the North Sea.
SHEET = (12_784, 305_000, 282_500, 620_000)


def to_globe(shape: shapely.Geometry) -> shapely.Geometry:
    """A shape in longitude and latitude."""
    return shapely.transform(shape, lambda points: np.column_stack(transform(CRS, "EPSG:4326", *points.T)))


def areas(path: Path, classes: tuple[str, ...]) -> list[shapely.Geometry]:
    """The areas of some classes, in longitude and latitude."""
    found = [json.dumps(f["geometry"]) for f in json.loads(path.read_text())["features"] if f["properties"]["legenda"] in classes]
    return [to_globe(shape) for shape in shapely.from_geojson(found)]
