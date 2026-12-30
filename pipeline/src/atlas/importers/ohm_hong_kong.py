"""What OpenHistoricalMap holds of Hong Kong: old shores, houses, piers, streams and fields, traced by volunteers from old
plans, with the years in which they came and went.

Every piece of sea that was filled is an outline of its own with the year in which it became land. The project's server
gives what the map holds today, so the stored file is the only copy of what the atlas used.
"""

from __future__ import annotations

import gzip
import json
import urllib.parse
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import shapely
import shapely.geometry.polygon

from atlas.fetch import USER_AGENT, Download
from atlas.importers.ohm_roads import year
from atlas.importers.osm import Feature

SOURCE_ID = "openhistoricalmap-hong-kong-2026"
FILE = "hong-kong.json.gz"
# South, west, north and east.
BOX = (22.185, 114.04, 22.425, 114.30)
KEYS = ("building", "natural", "landuse", "man_made", "place", "waterway", "aeroway", "railway")

_SERVER = "https://overpass-api.openhistoricalmap.org/api/interpreter"
_BOX = ",".join(map(str, BOX))
_QUERY = f"[out:json][timeout:600][bbox:{_BOX}];(" + "".join(f'way["{key}"];' for key in KEYS) + 'rel["natural"="water"];rel["building"];);out geom qt;'
# Relations of the open sea run along whole coasts.
_LONGEST = 60_000


def _ask(target: Path) -> None:
    request = urllib.request.Request(_SERVER, urllib.parse.urlencode({"data": _QUERY}).encode(), {"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(request, timeout=900) as answer:
        raw = answer.read()
    found = json.loads(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw)
    # A query that ran out of time still answers with 200, and says so at its end.
    if remark := found.get("remark"):
        raise RuntimeError(remark)
    kept = [e for e in found["elements"] if sum(len(m.get("geometry") or ()) for m in e.get("members", ())) < _LONGEST]
    with gzip.open(target, "wt") as file:
        json.dump({"osm3s": found.get("osm3s"), "elements": kept}, file, ensure_ascii=False)


DOWNLOADS = [Download(FILE, f"{_SERVER}?data={urllib.parse.quote(_QUERY)}", None, write=_ask)]


def read(path: Path) -> Iterator[Feature]:
    """Every closed way and relation as an area, and every other way as a line."""
    with gzip.open(path, "rt") as file:
        elements = json.load(file)["elements"]
    for e in elements:
        tags = e.get("tags") or {}
        if "license" in tags:
            continue
        name = e["type"][0] + str(e["id"])
        if e["type"] == "way":
            ring = [(p["lon"], p["lat"]) for p in e.get("geometry", ()) if p]
            if len(ring) < 2:
                continue
            line = shapely.LineString(ring)
            shape = shapely.make_valid(shapely.Polygon(ring)) if len(ring) > 3 and ring[0] == ring[-1] else line
        else:
            rings = {role: [shapely.LineString([(p["lon"], p["lat"]) for p in m["geometry"] if p]) for m in e["members"]
                            if (m.get("role") or "outer") == role and len([p for p in m.get("geometry") or () if p]) > 1] for role in ("outer", "inner")}
            shape, holes = (shapely.union_all(shapely.get_parts(shapely.polygonize([shapely.union_all(rings[role])]))) if rings[role] else shapely.Polygon() for role in ("outer", "inner"))
            shape = shape.difference(holes)
        if not shape.is_empty:
            yield Feature(name, tags, shape)


def years(feature: Feature) -> tuple[int | None, int | None]:
    """The years in which a feature came and went, where the map knows them."""
    return year(feature.tags.get("start_date")), year(feature.tags.get("end_date"))
