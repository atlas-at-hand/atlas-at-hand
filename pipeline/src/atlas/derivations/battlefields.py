"""The ground under the battles: fields, woods, waters, roads, houses and relief as they were on the day.

Writes `<release>/battlefields/<happening>.json` and `<happening>.webp`, the shading of its relief, for
web/src/happenings/field/, and `index.json`, which says where each lies. Shapes are in metres east and north of `center`,
on the flat map that World at War's battle sites use (`_metres`). Times are minutes as in the happening's own file.
"""

from __future__ import annotations

import io
import json
import math
import re
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

from atlas.catalogue import Uncertainty, VectorSet, build_catalogue, write_vectors
from atlas.derivations import happenings
from atlas.fetch import SourceLock, raw_path
from atlas.importers.battlefields import COMMITS, SOURCE_ID, name_of
from atlas.sources import SourceRecord, publication_blockers

FOLDER = "battlefields"
METHOD = (
    "Drawn by hand from period maps, regional studies and OpenStreetMap, on today's relief without its modern works. "
    "Houses inside a drawn block, single trees and the pattern of fields are filled in by the map."
)
UNCERTAINTY = "The lie of the land is well known. Which field bore what, and the edges of woods, are often estimates."
ATTRIBUTION = (
    "Battlefields based on World at War by Mats Larsson, https://github.com/matsakelarsson/world-at-war, changed; "
    "battlefields' relief: Copernicus GLO-30 (© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA), "
    "RGE ALTI (IGN, Licence Ouverte 2.0), © Environment Agency copyright and/or database right 2022 (OGL v3.0), Maa- ja Ruumiamet, GEDTM30 (Ho et al. 2025, CC BY 4.0), "
    "Höhendaten © BEV (CC BY 4.0) and 国土地理院 (地理院タイル), changed; battlefields' waters and woods: © OpenStreetMap contributors (ODbL), "
    "EMODnet Bathymetry Consortium, ETOPO 2022 (NOAA), Stadt Wien – data.wien.gv.at (CC BY 4.0), © Natural England (OGL v3.0) and the US National Park Service"
)
# Roads and waters bend, and are drawn as smooth curves through their points.
SMOOTH = {"road", "track", "railway", "stream", "river", "frozen-river", "ditch"}


def _metres(points: object, center: tuple[float, float]) -> np.ndarray:
    lon, lat = center
    return (np.asarray(points, float).reshape(-1, 2) - [lon, lat]) * [111_320 * math.cos(math.radians(lat)), 110_540]


def smooth(line: np.ndarray) -> np.ndarray:
    """A line with its corners cut three times (Chaikin), without the points it can do without."""
    for _ in range(3):
        if len(line) < 3:
            return line
        a, b = line[:-1], line[1:]
        cut = np.stack([a * 0.75 + b * 0.25, a * 0.25 + b * 0.75], axis=1).reshape(-1, 2)
        line = np.concatenate([line[:1], cut, line[-1:]])
    return thin(line, 0.25)


def thin(line: np.ndarray, tolerance: float) -> np.ndarray:
    """A line without the points that lie closer than a tolerance to it (Douglas and Peucker)."""
    keep = np.zeros(len(line), bool)
    keep[[0, -1]] = True
    todo = [(0, len(line) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        way = line[b] - line[a]
        off = line[a + 1 : b] - line[a]
        long = math.hypot(*way)
        away = np.abs(way[0] * off[:, 1] - way[1] * off[:, 0]) / long if long else np.hypot(off[:, 0], off[:, 1])
        k = int(away.argmax())
        if away[k] > tolerance:
            keep[a + 1 + k] = True
            todo += [(a, a + 1 + k), (a + 1 + k, b)]
    return line[keep]


def _flat(line: np.ndarray, digits: int) -> list[float]:
    """x, y, x, y and so on: half as many brackets as pairs."""
    return [int(v) if v == int(v) else v for v in np.round(line, digits).ravel().tolist()]


def _shapes(feature: dict, center: tuple[float, float], digits: int) -> dict:
    if "polygon" in feature or "polygons" in feature:
        return {"rings": [_flat(_metres(ring, center), digits) for ring in feature.get("polygons") or [feature["polygon"]]]}
    if "line" in feature or "lines" in feature:
        lines = [_metres(line, center) for line in feature.get("lines") or [feature["line"]]]
        bends = feature["kind"] in SMOOTH and feature.get("smooth") is not False
        return {"lines": [_flat(smooth(line) if bends else line, digits) for line in lines]}
    return {"at": _flat(_metres(feature["at"], center), digits)}


def field(battle: dict, relief: dict) -> dict:
    """The ground of a battle as the map reads it."""
    center, terrain = tuple(battle["view"]["center"]), battle["terrain"]
    start = happenings._minute(battle["start"]) // happenings.DAY * happenings.DAY
    west, south, east, north = relief["bbox"]
    # A field of a hundred kilometres is never seen close enough for a decimetre to matter.
    digits = 0 if max(battle["view"]["size_km"]) > 50 else 1
    times = lambda one: {key: happenings._minute(one[key]) - start for key in ("from", "until") if one.get(key)}
    features = []
    for one in terrain.get("features") or []:
        extra = {key: value for key, value in (("name", one.get("name")), ("settlement", one.get("settlement")), ("width", one.get("width_m"))) if value}
        features.append({"kind": one["kind"], **extra, **({"named": False} if one.get("named") is False else {}), **times(one), **_shapes(one, center, digits)})
    ground = terrain.get("ground") or {}
    areas = []
    for one in ground.get("areas") or []:
        label = one.get("label", one.get("name") if one["kind"] in ("woods", "marsh") else None)
        areas.append({"kind": one["kind"], **({"label": label} if label else {}), **times(one), **_shapes(one, center, digits)})
    return {
        "center": center, "box": [_flat(_metres(corner, center), 0) for corner in ((west, south), (east, north))],
        "ground": (ground.get("default") or {}).get("kind"), "areas": areas, "features": features,
        "interval": relief["interval"],
        "contours": [{"height": c["elev"], "lines": [_flat(thin(_metres(line, center), relief["resolution_m"] / 8), 0) for line in c["lines"]]} for c in relief["contours"]],
        # Without the names of the scripts that read it.
        "relief": re.sub(r"[,;]? ?research/[\w./-]+", "", relief["source"]).replace(" ()", ""),
    }


def battlefields(record: SourceRecord, lock: SourceLock, data: Path, release: str) -> list[VectorSet]:
    known = {one.id: one for one in happenings.everything()[0]}
    root = data / "web" / release
    folder = root / FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    fetched = lambda id, file: raw_path(data, lock.get(name_of(id, file)).sha256)
    index = {}
    for id in COMMITS:
        battle = yaml.load(fetched(id, "battle.yaml").read_text(), happenings.READER)
        relief = json.loads(fetched(id, "terrain/terrain.json").read_text())
        out = field(battle, relief)
        (folder / f"{id}.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
        picture = io.BytesIO()
        Image.open(fetched(id, "terrain/hillshade.png")).convert("RGBA").save(picture, "WEBP", quality=80, method=4)
        (folder / f"{id}.webp").write_bytes(picture.getvalue())
        index[id] = {"center": out["center"], "box": out["box"]}
        print(f"{id}: {(folder / f'{id}.json').stat().st_size / 1e3:.0f} kB and {len(picture.getvalue()) / 1e3:.0f} kB")
    (folder / "index.json").write_text(json.dumps(index, separators=(",", ":")))
    years = [happenings.date_of(known[id].start // happenings.DAY)[0] for id in COMMITS]
    product = VectorSet(
        id=FOLDER, layer="happenings", title="Battlefields", source_id=record.id, evidence_class="derived_estimate", method=METHOD,
        uncertainty=Uncertainty(state="qualitative", text=UNCERTAINTY), attribution=ATTRIBUTION, citation=str(record.citation),
        publishable=not publication_blockers(record), first_year=min(years), last_year=max(years), legend=(), index=f"{FOLDER}/index.json",
    )
    write_vectors(root, product)
    build_catalogue(root)
    return [product]


STEPS = {"battlefields": battlefields}
