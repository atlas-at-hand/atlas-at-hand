"""The city of Rome, from hilltop villages to today, for the map close up.

Writes to <release>/rome/:

- index.json: landmarks with the recipes they are drawn from, walls, bridges, aqueducts, streets, names, the stages of
  the city's story, its population, and where the other files are (web/src/city/model.ts)
- ground.webp and inner.webp: heights (ground.py)
- cover.webp: from when until when the ground was built on
- land.webp: the river, and today's parks and fields
- tiles/<column>-<row>.bin: houses and trees with their years (buildings.py)

The landmarks' dates and sizes, the walls and the city's outlines are written by hand in content/rome. Houses of today
are OpenStreetMap's (modern.py), and the ancient ones are laid out by rule (fabric.py).
"""

from __future__ import annotations

import json
import pickle
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import Uncertainty, VectorSet, build_catalogue, write_vectors
from atlas.derivations.rome import fabric, ground, landmarks, modern, place, trees
from atlas.derivations.rome.buildings import TILE, Building, write
from atlas.fetch import load_lock, raw_path
from atlas.importers import istat_2011, osm_rome, tinitaly
from atlas.paths import SOURCES_DIR
from atlas.sources import SourceRecord, get_source, publication_blockers

INPUTS = (osm_rome.SOURCE_ID, istat_2011.SOURCE_ID, tinitaly.SOURCE_ID)
ROME = 58091
MARGIN = 0.01

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the ground plan is known, the "
    "rest is a plain reconstruction. Today's buildings are OpenStreetMap's outlines. Most have no known year, so they share out "
    "over the periods that the census of 2011 counted in their neighbourhood. In the old centre, houses take their years from "
    "outlines of the city drawn by hand, and those before about 1450 stand on today's lots. The houses of the ancient city are "
    "laid out by rule inside such outlines, between the known streets. The ground is today's."
)
UNCERTAINTY = (
    "No single ordinary house before 1870 is evidence of a house in that place. Rubble has raised the valleys by 5 to 15 metres since "
    "antiquity, and hills such as the Velia were cut away, which the ground does not show. The river's banks are today's."
)
ATTRIBUTION = "© OpenStreetMap contributors (ODbL); heights TINITALY 1.1 (INGV, CC BY 4.0); Istat census 2011 (CC BY 4.0)"

PARKS = {"park": 420, "garden": 420, "golf_course": 900, "nature_reserve": 900}
WOODS = {"wood": 230, "forest": 230, "scrub": 520, "cemetery": 420}
FIELDS = {"farmland", "orchard", "vineyard", "meadow", "greenhouse_horticulture", "allotments"}


def rome(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    records = [record, *(get_source(name) for name in INPUTS)]
    root = data_dir / "web" / release
    folder = root / record.id
    features = osm(data_dir)
    geography, entries = place.content("geography"), place.content("landmarks")

    heights = ground.heights({f.name: raw_path(data_dir, f.sha256) for f in _lock(tinitaly.SOURCE_ID).files})

    water, green, fields = land(features)
    river = shapely.union_all([s for s in water if s.area > 2500])
    ground.write_land(folder / "land.webp", water, [s for s, _ in green], fields)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    # Around the ancient landmarks in the city lay streets and squares of their own.
    city = fabric.outlines(geography["growth"])[-1][1]
    around = [(shape.buffer(8), start, min(end, 600)) for shape, start, end in taken if start < 400 and city.contains(shape.centroid)]
    taken += squares
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    census = _lock(istat_2011.SOURCE_ID)
    sections = istat_2011.read(*(raw_path(data_dir, census.get(n).sha256) for n in (istat_2011.COUNTS, istat_2011.BOUNDS)), ROME)
    standing = landmarks.cleared(modern.buildings(features, sections, geography, {e["osm"] for e in entries if "osm" in e}), taken)
    standing += landmarks.cleared(fabric.lost_quarters(geography, river), taken)
    ancient = landmarks.cleared(fabric.ancient(geography, heights, river), taken)
    widest = fabric.outlines(geography["growth"])[-1][1]
    country = landmarks.cleared(fabric.farms(heights, river, widest), taken)
    ancient = landmarks.replaced([*ancient, *country], standing)
    houses = [*standing, *ancient]
    ground.write_cover(folder / "cover.webp", houses, [*squares, *around])

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    old_town = shapely.prepared.prep(fabric.outlines(geography["later"])[-1][1])
    roads = modern.ways(features, old_town, cKDTree(middles), np.array([b.start for b in standing]))
    streets = [{"from": place.year(s["from"]), "to": place.year(s["to"]), "width": s["width"], "surface": "stone" if place.year(s["to"]) > 0 else "earth",
                "points": np.round(np.array(place.line(s["points"]).segmentize(60).coords), 1).tolist()} for s in geography["streets"]]
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1890) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 7000]
    planted = trees.plant(green, avenues, geography, river, houses + taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    index = {
        "id": record.id, "name": "Rome", "lat": place.LAT, "lon": place.LON, "half": place.HALF, "inner": place.INNER, "first_year": -999,
        "ground": f"{record.id}/ground.webp", "inner_ground": f"{record.id}/inner.webp", "cover": f"{record.id}/cover.webp", "land": f"{record.id}/land.webp",
        "step": ground.STEP, "low": ground.LOW, "tile": TILE,
        "tiles": [{**t, "path": f"{record.id}/tiles/{t['path']}"} for t in tiles],
        "landmarks": marks, "lines": landmarks.lines(geography, features, heights, river), "ways": [*streets, *roads],
        "lake": oval(geography["lake"]), "park": oval(geography["lake"]["park"]),
        "stages": [{**s, "year": place.year(s["year"])} for s in place.content("stages")],
        "population": [{**p, "year": place.year(p["year"])} for p in place.content("population")],
        "quarters": [quarter(q, heights) for q in geography["quarters"]],
        "method": METHOD, "uncertainty": UNCERTAINTY, "attribution": ATTRIBUTION,
        "sources": [{"name": r.name, "licence": str(r.licence), "url": r.url} for r in records],
    }
    (folder / "index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")))
    product = VectorSet(
        id=record.id, layer="cities", title="Rome", source_id=record.id, evidence_class="derived_estimate", method=METHOD,
        uncertainty=Uncertainty(state="qualitative", text=UNCERTAINTY), attribution=ATTRIBUTION,
        citation=" ".join(str(r.citation) for r in records), publishable=not any(publication_blockers(r) for r in records),
        first_year=index["first_year"], legend=(), index=f"{record.id}/index.json")
    write_vectors(root, product)
    build_catalogue(root)
    print(f"{len(houses):,} houses, {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return [product]


def _lock(source_id: str):
    lock = load_lock(SOURCES_DIR, source_id)
    if lock is None:
        raise SystemExit(f"run `atlas fetch {source_id}` first")
    return lock


def osm(data_dir: Path) -> list[osm_rome.Feature]:
    """The features around Rome. Reading the extract takes two minutes, so they are kept in data/derived."""
    file = _lock(osm_rome.SOURCE_ID).get(osm_rome.FILE)
    kept = data_dir / "derived" / f"rome-osm-{file.sha256[:12]}.pickle"
    if kept.exists():
        return pickle.loads(kept.read_bytes())
    lon, lat = place.to_globe([-place.HALF, place.HALF], [-place.HALF, place.HALF])
    features = list(osm_rome.read(raw_path(data_dir, file.sha256), (lon[0] - MARGIN, lat[0] - MARGIN, lon[1] + MARGIN, lat[1] + MARGIN)))
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_bytes(pickle.dumps(features))
    return features


def land(features: list[osm_rome.Feature]) -> tuple[list, list, list]:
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


STEPS = {"city": rome}
