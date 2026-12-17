"""The open data of the City of Vienna (data.wien.gv.at): its buildings with the period each was built in, the land and
the buildings of the cadastre of 1829, the Danube of 1829, the Roman camp, the walls and bastions, and settlements that
maps and digs date. Each layer comes from the city's map service as GeoJSON in longitude and latitude.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode

import shapely

from atlas.fetch import Download, SourceLock, raw_path

SOURCE_ID = "wien-ogd-2026"
_BASE = "https://data.wien.gv.at/daten/geo"
# Layers small enough for one answer.
LAYERS = ("FRANZKATOGD", "HISTGEWAESSEROGD", "STADTBEFESTIGOGD", "MITTELALTBEFESTOGD", "MITTELALTSDLGOGD", "FORTIFIKATIONOGD",
          "ARCHAEOSDLGOGD", "ARCHAEOSTRASSENOGD", "ARCHAEODATIERUNGOGD", "GEBAEUDEINFOOGD", "MITTELALTMAUEROGD", "HISTGARTENOGD")
# Larger ones come in pages: the fields that are read, the field to sort by, and how many there were when they were reviewed.
PAGED = {
    "BAUPERIODEDETAILOGD": (("OBJ_STR", "OBJ_STR2", "BAUTYP"), "OBJECTID", 440_956),
    "FMZKBKMOGD": (("F_KLASSE", "O_KOTE", "T_KOTE"), "FMZK_ID", 679_415),
}
PAGE = 50_000
# The periods of BAUPERIODEDETAILOGD (OBJ_STR): their first and last year. 0 and empty are not known.
PERIODS = {1: (None, 1682), 2: (1683, 1740), 3: (1741, 1780), 4: (1781, 1848), 5: (1849, 1859), 6: (1860, 1883), 7: (1884, 1918),
           8: (1919, 1945), 9: (1946, 1976), 10: (1977, 2025)}
# Where the city knows less, OBJ_STR2 gives a coarser period.
COARSE = {30: (None, 1848), 31: (1849, 1918), 32: (1919, 1945), 33: (1946, 2025)}


def _layer(name: str) -> Download:
    query = {"service": "WFS", "version": "1.1.0", "request": "GetFeature", "typeName": f"ogdwien:{name}", "srsName": "EPSG:4326", "outputFormat": "json"}
    return Download(f"{name}.json", f"{_BASE}?{urlencode(query)}", None)


def _page(name: str, first: int) -> Download:
    fields, order, _ = PAGED[name]
    query = {"service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeNames": f"ogdwien:{name}", "srsName": "EPSG:4326", "outputFormat": "json",
             "propertyName": ",".join([*fields, "SHAPE"]), "sortBy": order, "count": PAGE, "startIndex": first}
    return Download(f"{name}-{first:07}.json", f"{_BASE}?{urlencode(query)}", None)


DOWNLOADS = [*(_layer(name) for name in LAYERS), *(_page(name, first) for name, (_, _, last) in PAGED.items() for first in range(0, last + PAGE, PAGE))]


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
