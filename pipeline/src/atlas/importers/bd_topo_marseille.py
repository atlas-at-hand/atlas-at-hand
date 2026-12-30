"""Today's buildings of Marseille and around from IGN's BD TOPO, with their heights, floors and years.

IGN's service answers 5,000 buildings at a time, sorted by their number (`cleabs`). Sheds (`construction_legere`) and
buildings that are planned or gone are not asked for. The year (`date_d_apparition`) comes from the tax office's files,
where an owner once stated it. Most years before about 1900 are rounded, and about a third of the buildings have none.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

import numpy as np
import shapely
from rasterio.warp import transform

from atlas.fetch import Download

SOURCE_ID = "ign-bd-topo-marseille-2026"
CRS = "EPSG:2154"
# West, south, east and north, a little more than the city's square.
BOX = (879_400, 6_233_400, 906_400, 6_260_400)
PAGE = 5000
# The service counted 264,996 buildings on 30 December 2026.
PAGES = 53
_FILTER = quote(f"BBOX(geometrie,{','.join(map(str, BOX))},'{CRS}') AND construction_legere=false AND etat_de_l_objet='En service'")
_URL = ("https://data.geopf.fr/wfs/ows?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=BDTOPO_V3:batiment&OUTPUTFORMAT=application/json"
        f"&SRSNAME={CRS}&SORTBY=cleabs&PROPERTYNAME=cleabs,nature,usage_1,date_d_apparition,nombre_d_etages,hauteur,geometrie&CQL_FILTER={_FILTER}&COUNT={PAGE}")
DOWNLOADS = [Download(f"batiment-{page:02}.json", f"{_URL}&STARTINDEX={page * PAGE}", None) for page in range(PAGES)]


@dataclass(frozen=True)
class Record:
    """A building of today, its outline in degrees."""

    id: str
    shape: shapely.Geometry
    year: int | None
    height: float | None
    floors: int | None
    nature: str
    use: str


def read(path: Path) -> list[Record]:
    features = json.loads(path.read_text())["features"]
    shapes = shapely.transform(shapely.force_2d([shapely.geometry.shape(f["geometry"]) for f in features]), _globe)
    out = []
    for shape, tags in zip(shapes, (f["properties"] for f in features), strict=True):
        year = tags["date_d_apparition"]
        out.append(Record(tags["cleabs"], shape, int(year[:4]) if year else None, tags["hauteur"], tags["nombre_d_etages"], tags["nature"] or "", tags["usage_1"] or ""))
    return out


def _globe(points: np.ndarray) -> np.ndarray:
    lon, lat = transform(CRS, "EPSG:4326", points[:, 0], points[:, 1])
    return np.column_stack([lon, lat])
