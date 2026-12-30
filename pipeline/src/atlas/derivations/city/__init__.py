"""What the cities share: places on a plane, houses in tiles, ground, landmarks and the files for the map close up.

Each city is a package of its own beside this one, with its hand-written files in content/<city>. It writes to
<release>/<city>/:

- index.json: landmarks with the recipes they are drawn from, walls, bridges, aqueducts, streets, names, the stages of
  the city's story, its population, and where the other files are (web/src/city/model.ts)
- ground.webp and inner.webp: heights (ground.py)
- ground-before.webp: the heights before people changed the land itself, for a city that has them (corinth/water.py), and
  inner-before.webp: the same for the finer middle, where the change reaches it (pergamon/relief.py). A city with more than one earlier ground names them itself (olympia)
- cover.webp: from when until when the ground was built on
- land.webp: the water, and today's parks and fields
- fields.webp: the fields of each age, for a city that has them (fields.py)
- shores-<n>.webp: the water of earlier ages, three to a file (shores.py)
- cover-half.webp, land-half.webp, fields-half.webp and shores-<n>-half.webp: the same with half the cells, for phones (ground.write_half)
- tiles/<column>-<row>.bin: houses and trees with their years (buildings.py)
"""

from __future__ import annotations

import json
import pickle
from pathlib import Path

import numpy as np
import shapely

from atlas.catalogue import Uncertainty, VectorSet, build_catalogue, write_vectors
from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import TILE, Building
from atlas.fetch import SourceLock, load_lock, raw_path
from atlas.importers import osm as reader
from atlas.paths import SOURCES_DIR
from atlas.sources import SourceRecord, publication_blockers

MARGIN = 0.01
PARKS = {"park": 420, "garden": 420, "golf_course": 900, "nature_reserve": 900}
WOODS = {"wood": 230, "forest": 230, "scrub": 520, "cemetery": 420}
FIELDS = {"farmland", "orchard", "vineyard", "meadow", "greenhouse_horticulture", "allotments"}


def lock(source_id: str) -> SourceLock:
    found = load_lock(SOURCES_DIR, source_id)
    if found is None:
        raise SystemExit(f"run `atlas fetch {source_id}` first")
    return found


def osm(data_dir: Path, source_id: str, name: str) -> list[reader.Feature]:
    """The features around the city. Reading an extract takes minutes, so they are kept in data/derived."""
    file = lock(source_id).get(name)
    kept = data_dir / "derived" / f"{place.here().id}-osm-{file.sha256[:12]}.pickle"
    if kept.exists():
        return pickle.loads(kept.read_bytes())
    lon, lat = place.to_globe([-place.HALF, place.HALF], [-place.HALF, place.HALF])
    features = list(reader.read(raw_path(data_dir, file.sha256), (lon[0] - MARGIN, lat[0] - MARGIN, lon[1] + MARGIN, lat[1] + MARGIN)))
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_bytes(pickle.dumps(features))
    return features


def land(features: list[reader.Feature]) -> tuple[list, list, list]:
    """Today's water, green land with the square metres per tree, and fields."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    water, green, fields = [], [], []
    for f in features:
        if not f.shape.geom_type.endswith("Polygon"):
            continue
        tags = {f.tags.get(k) for k in ("natural", "landuse", "leisure")}
        is_water = f.tags.get("natural") == "water" and f.tags.get("water") not in ("pool", "fountain", "wastewater", "basin")
        dense = min((v for k, v in (PARKS | WOODS).items() if k in tags), default=None)
        if not (is_water or dense or tags & FIELDS):
            continue
        shape = shapely.make_valid(place.plane(f.shape)).intersection(window)
        for part in place.polygons(shape):
            if is_water:
                water.append(part)
            elif dense:
                if part.area > 300:
                    green.append((part, dense))
            else:
                fields.append(part)
    return water, green, fields


def taken_land(taken: list) -> list[Building]:
    """The landmarks' land as buildings, so that no tree stands in one."""
    return [Building(part, "hall", 1, start, end) for shape, start, end in taken for part in place.polygons(shape)]


def oval(entry: dict) -> dict:
    """The lake of Nero's garden or the park around it, for the index."""
    x, y = place.spot(entry["at"])
    return {"at": [round(x, 1), round(y, 1)], "size": entry["size"], "from": place.year(entry["from"]), "to": place.year(entry["to"])}


def quarter(entry: dict, heights: ground.Ground) -> dict:
    x, y = place.spot(entry["at"])
    return {"name": entry["name"], "lat": entry["at"][0], "lon": entry["at"][1], "z": round(float(heights.at(x, y)[0]), 1), "kind": entry["kind"],
            "from": place.year(entry["from"]), "to": place.year(entry["to"])}


def streets(entries: list[dict], water=None, every: float = 60) -> list[dict]:
    """The hand-drawn streets for the index, without what would lie in the water. They follow the ground `every` so many metres."""
    return [{"from": place.year(s["from"]), "to": place.year(s["to"]), "width": s["width"], "surface": s.get("surface") or ("stone" if place.year(s["to"]) > 0 else "earth"),
             "points": np.round(np.array(piece.segmentize(every).coords), 1).tolist()}
            for s in entries for piece in shapely.get_parts(place.line(s["points"]) if water is None else place.line(s["points"]).difference(water)) if piece.length > 5]


def publish(root: Path, records: list[SourceRecord], parts: dict, *, title: str, method: str, uncertainty: str, attribution: str) -> VectorSet:
    """Write the index and tell the catalogue of the city. The first record is the city's own."""
    city = place.here()
    index = {
        "id": city.id, "name": title, "lat": city.lat, "lon": city.lon, "half": place.HALF, "inner": place.INNER, "first_year": city.first,
        "ground": f"{city.id}/ground.webp", "inner_ground": f"{city.id}/inner.webp", "cover": f"{city.id}/cover.webp", "land": f"{city.id}/land.webp",
        "step": city.step, "low": city.low, **({"base": city.base} if city.base else {}), **({"datum": city.datum} if city.datum else {}),
        **({"inner_at": list(city.fine)} if city.fine != (0.0, 0.0) else {}), "tile": TILE,
        **parts, "tiles": [{**t, "path": f"{city.id}/tiles/{t['path']}"} for t in parts["tiles"]],
        "stages": [{**s, "year": place.year(s["year"])} for s in place.content("stages")],
        "population": [{**p, "year": place.year(p["year"])} for p in place.content("population")],
        "method": method, "uncertainty": uncertainty, "attribution": attribution,
        "sources": [{"name": r.name, "licence": str(r.licence), "url": r.url} for r in records],
    }
    # Phones load the pictures of codes and distances at half size.
    index["cover_half"] = ground.write_half(root, index["cover"], "codes")
    index["land_half"] = ground.write_half(root, index["land"], "land")
    if "fields" in index:
        index["fields_half"] = ground.write_half(root, index["fields"], "codes")
    if "shores" in index:
        halves = {path: ground.write_half(root, path, "distances") for path in sorted({s["path"] for s in index["shores"]})}
        index["shores"] = [{**s, "half": halves[s["path"]]} for s in index["shores"]]
    (root / city.id / "index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")))
    product = VectorSet(
        id=city.id, layer="cities", title=title, source_id=city.id, evidence_class="derived_estimate", method=method,
        uncertainty=Uncertainty(state="qualitative", text=uncertainty), attribution=attribution,
        citation=" ".join(str(r.citation) for r in records), publishable=not any(publication_blockers(r) for r in records),
        first_year=index["first_year"], legend=(), index=f"{city.id}/index.json")
    write_vectors(root, product)
    build_catalogue(root)
    return product
