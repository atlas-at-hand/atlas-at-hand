"""States, borders, inland water and peoples from World at War, as files for the map.

Writes to <release>/<source>/:

- regions.json: the topology of every area, lake and river (TopoJSON arcs), whole
  instead of cut in two, and the outlines of marshes and deltas. The browser makes
  its triangles and lines from it.
- index.json: polities, the year of every border change, where each file of changes
  starts, treaty lines, and the periods of dated lakes, drowned rivers and marshes.
- peoples.json: where peoples without a state lived, and migrations, with their periods.
- changes/<n>.json: border changes from entry n, with the owners before it.

Dates become astronomical years. The map shows a year as it stood at its end, as
World at War does, so a change in 1648 shows from 1648 on.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from atlas.catalogue import LegendEntry, Uncertainty, VectorSet, build_catalogue, write_vectors
from atlas.colour import line_ink, mark_colour
from atlas.fetch import SourceLock, raw_path
from atlas.importers import world_at_war as source
from atlas.sources import SourceRecord, get_source, publication_blockers

INPUTS = ("historical-basemaps-4b5039e", "natural-earth-ca96624")
ATTRIBUTION = (
    "Based on World at War by Mats Larsson, https://github.com/matsakelarsson/world-at-war, changed; "
    "borders drafted from historical-basemaps (GPL-3.0)"
)
WATER_ATTRIBUTION = (
    "Based on World at War by Mats Larsson, https://github.com/matsakelarsson/world-at-war, changed; "
    "Made with Natural Earth"
)
BORDER_COLOUR = "#262c34"
RIVER_COLOUR = "#4f86b3"
LAKE_COLOUR = "#9fc3dc"
MARSH_COLOUR = "#5f8db1"

METHOD = (
    "World at War's border timeline: the owner of each of its 5,263 areas, from maps of 48 years drafted "
    "from historical-basemaps and corrected by hand, and from hand-written dated events. The areas are "
    "Natural Earth's modern regions, some cut further, so a border follows the edge of a modern region "
    "unless the region was cut. The map shows a year as it stood at its end. Land without a colour has no "
    "polity in the source, which does not mean that nobody lived there. Dashed lines are limits that "
    "colonial treaties named over land neither side held."
)
WATER_METHOD = (
    "Modern rivers and lakes from Natural Earth, as World at War shows them from 3000 BCE. Reservoirs show "
    "from the year of their dam, the rivers they drowned until then, canals from their opening, and shrunken "
    "or drained lakes at their old shores until they shrank. Other courses and shores are today's, and "
    "older ones are not mapped. Marshes and deltas are approximate extents drawn by hand, most of them "
    "until they were drained."
)
PEOPLES_METHOD = (
    "World at War's hand-drawn outlines of where peoples without a state of their own lived, for a period at "
    "a time, and the general way migrations went. The outlines are approximate, so the map draws them as soft "
    "marks without an edge, blurred over about 60 km, and never as borders. Peoples that held a state are on "
    "the map as that state. A place without a mark is not shown to have been empty."
)


def periods(raw: list[list[str | None]]) -> list[list[int | None]]:
    """World at War's [from, until) periods in years. None leaves that side open."""
    return [[None if key is None else source.key_year(key) for key in period] for period in raw]


def polity(raw: dict) -> dict:
    out = {"id": raw["id"], "name": raw["name"], "colour": raw["color"]}
    if raw.get("names"):
        # Earlier names, each held until the year given.
        out["names"] = [[source.key_year(until), name] for until, name in raw["names"]]
    return out


def shape(raw: dict) -> dict:
    """A region, lake or river, with short keys: arcs, n(ame), r(ank) and w(ater entry)."""
    properties = raw.get("properties", {})
    kept = {key: properties[old] for key, old in (("n", "name"), ("r", "r"), ("w", "w")) if old in properties}
    arcs = raw.get("arcs", [])
    # One nesting for every shape: polygons of rings, or a river's lines.
    return {"arcs": [arcs] if raw.get("type") in ("Polygon", "LineString") else arcs, **kept}


def size(rings: list[list[list[float]]]) -> float:
    """How far a shape reaches from its middle, in radians. Larger peoples lie under smaller ones."""
    points = []
    for lon, lat in (point for ring in rings for point in ring):
        l, p = math.radians(lon), math.radians(lat)
        points.append((math.cos(p) * math.cos(l), math.cos(p) * math.sin(l), math.sin(p)))
    middle = [sum(axis) for axis in zip(*points)]
    length = math.hypot(*middle) or 1
    return math.acos(max(-1, min(1, min(sum(a * b for a, b in zip(p, middle)) / length for p in points))))


def people(raw: dict) -> dict:
    def period(item: dict) -> list[int | None]:
        return periods([[item["k"], item["e"]]])[0]

    return {
        "name": raw["name"],
        "note": raw.get("note", ""),
        "sources": [source["title"] for source in raw.get("sources", [])],
        "colour": mark_colour(raw["color"]),
        "ink": line_ink(raw["color"]),
        # Even-odd: a ring inside another is a hole.
        "ranges": [{"period": period(r), "size": round(size(r["rings"]), 5), "rings": r["rings"]} for r in raw["ranges"]],
        "moves": [{"period": period(m), "path": m["path"]} for m in raw.get("moves", [])],
    }


def topology(near: dict, far: dict) -> dict:
    whole = source.join_topology(near, far)
    return {
        "scale": whole["transform"]["scale"],
        "translate": whole["transform"]["translate"],
        "arcs": whole["arcs"],
        **{name: [shape(raw) for raw in whole["objects"][name]] for name in ("atoms", "world", "lakes", "rivers")},
    }


def states(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[VectorSet]:
    def read(name: str):
        return json.loads(raw_path(data_dir, lock.get(name).sha256).read_text())

    release_root = data_dir / "web" / release
    folder = release_root / record.id
    borders, labels = read(source.BORDERS), read(source.LABELS)
    if tuple(borders["buckets"]["borders"]) != source.BUCKETS:
        raise ValueError("borders.json lists other border files than atlas.importers.world_at_war.BUCKETS")
    peoples = read(source.PEOPLES)
    regions = topology(read(source.NEAR), read(source.FAR))
    # Marshes have periods like the dated lakes, and come after them.
    regions["marshes"] = [
        {"kind": marsh["kind"], "rings": marsh["rings"], "w": len(labels["water"]) + i}
        for i, marsh in enumerate(labels["marshes"])
    ]
    years = [source.key_year(key) for key in borders["keys"]]
    if years != sorted(years):
        raise ValueError("border changes are not in date order")

    changes = {}
    for bucket in source.BUCKETS:
        chunk = read(source.bucket_file(bucket))
        if len(chunk["base"]) != len(regions["atoms"]):
            raise ValueError(f"{bucket}: {len(chunk['base'])} owners for {len(regions['atoms'])} areas")
        changes[chunk["start"]] = {
            "base": chunk["base"],
            "entries": [{"date": e["d"], "note": e["s"], "owners": e["c"]} for e in chunk["entries"]],
        }
    starts = sorted(changes)
    for start, end in zip(starts, [*starts[1:], len(years)]):
        if len(changes[start]["entries"]) != end - start:
            raise ValueError(f"the border file from entry {start} does not reach the next one")

    index = {
        "regions": f"{record.id}/regions.json",
        "polities": [polity(p) for p in borders["polities"]],
        "years": years,
        "changes": [{"start": start, "path": f"{record.id}/changes/{start}.json"} for start in starts],
        "water": [
            *(periods(w["periods"]) for w in labels["water"]),
            *(periods([[marsh["from"], marsh["until"]]]) for marsh in labels["marshes"]),
        ],
        "peoples": f"{record.id}/peoples.json",
        "treaty_lines": [
            {"name": line["name"], "inks": [line_ink(c) for c in line["colors"]],
             "periods": periods(line["periods"]), "lines": line["lines"]}
            for line in peoples["lines"]
        ],
    }
    _write(folder / "regions.json", regions)
    _write(folder / "index.json", index)
    _write(folder / "peoples.json", [people(p) for p in peoples["peoples"]])
    for start in starts:
        _write(folder / "changes" / f"{start}.json", changes[start])

    records = [record, *(get_source(source_id) for source_id in INPUTS)]
    common = {
        "source_id": record.id,
        # Published maps, and not computed by the atlas.
        "evidence_class": "reconstruction",
        "first_year": years[0],
        "publishable": not any(publication_blockers(r) for r in records),
        "index": f"{record.id}/index.json",
    }
    citation = " ".join(str(r.citation) for r in records)
    products = [
        VectorSet(
            id=f"{record.id}-states", layer="states", title="World at War", method=METHOD,
            uncertainty=Uncertainty(state="qualitative", text=(
                "The source gives no distance. Notes mark automatic drafts, and borders follow modern regions.")),
            attribution=ATTRIBUTION, citation=citation,
            legend=(LegendEntry(label="Border", colour=BORDER_COLOUR),), **common),
        VectorSet(
            id=f"{record.id}-water", layer="inland_water", title="Natural Earth, dated by World at War",
            method=WATER_METHOD,
            uncertainty=Uncertainty(state="unknown"), attribution=WATER_ATTRIBUTION, citation=citation,
            legend=(LegendEntry(label="River", colour=RIVER_COLOUR), LegendEntry(label="Lake", colour=LAKE_COLOUR),
                    LegendEntry(label="Marsh or delta", colour=MARSH_COLOUR)),
            **common),
        VectorSet(
            id=f"{record.id}-peoples", layer="peoples", title="World at War", method=PEOPLES_METHOD,
            uncertainty=Uncertainty(state="qualitative", text="Approximate extents and directions. The source gives no distance."),
            attribution=ATTRIBUTION.split("; ")[0], citation=str(record.citation), legend=(), **common),
    ]
    for product in products:
        write_vectors(release_root, product)
    build_catalogue(release_root)
    return products


def _write(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")))


STEPS = {"states": states}
