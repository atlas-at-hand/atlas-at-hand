"""States, borders, inland water, peoples and wars from World at War, as files for the map.

Writes to <release>/<source>/:

- regions.json: the topology of every area, lake and river (TopoJSON arcs), whole
  instead of cut in two, and the outlines of marshes and deltas. The browser makes
  its triangles and lines from it.
- index.json: polities, the year of every border change, where each file of changes
  starts, treaty lines, and the periods of dated lakes, drowned rivers and marshes.
- peoples.json: where peoples without a state lived, and migrations, with their periods.
- states.json: when each state was on the map, when it was largest and where, for the
  search (state_times.py).
- names.json: names of regions, seas and passes with their periods, every capital, and
  the dates on which capitals come and go.
- changes/<n>.json: border changes from entry n, with the owners before it.
- wars.json: every war's name, years and number of steps, with the countries and the
  commanders in it.
- wars/<id>.json: one war with its sides and steps. Border changes come closer than a
  year apart in a war, so a step names the last change before its date, by its number.
- steps.json: for each war of wars.json in turn, its steps as [title, date as written,
  date, countries, commanders]. Countries are null where the step is about all of the
  war's. The search reads it, and so do the stories of a country and of a commander.
- commanders/<id>.json: one commander, with the trips between their wars.

Dates become astronomical years, with month and day behind the point where the source
gives them (key_date). The map shows a year as it stood at its end, as World at War does,
so a change in 1648 shows from 1648 on. A step of a war shows its own day.
"""

from __future__ import annotations

import json
import math
import re
import shutil
from bisect import bisect_right
from pathlib import Path

from atlas.catalogue import LegendEntry, Uncertainty, VectorSet, build_catalogue, write_vectors
from atlas.colour import line_ink, mark_colour, muted_fill
from atlas.derivations import shores, state_times
from atlas.importers import world_at_war as source
from atlas.sources import SourceRecord, get_source, publication_blockers

INPUTS = ("historical-basemaps-4b5039e", "natural-earth-ca96624")
ATTRIBUTION = (
    "Based on World at War by Mats Larsson, https://github.com/atlas-at-hand/world-at-war, changed; "
    "borders drafted from historical-basemaps (GPL-3.0)"
)
WATER_ATTRIBUTION = (
    "Based on World at War by Mats Larsson, https://github.com/atlas-at-hand/world-at-war, changed; "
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

WARS_METHOD = (
    "World at War's own accounts of wars, written from the sources listed with each war. A war's steps show "
    "the borders of their date. Arrows give the general way an army or fleet went, and fronts and occupied "
    "areas are approximate. An area made of modern regions follows their edges. On the last step, the land "
    "that changed hands is worked out from the borders before and after the war. Wars the source has not "
    "written up in steps have only a summary, and a war that is missing is not shown to be one that never was."
)


NAMES_METHOD = (
    "World at War's names: states under the name they had at the date, peoples, regions, seas and passes, and "
    "the capitals it dates. The map puts a state's name where it fits best in the part on screen, and leaves out "
    "names that do not fit or would cover another. So a missing name says nothing about the place. A ring marks "
    "a capital, and only capitals whose name has room are shown. Names are in English, most in today's form."
)
# World at War's classes for a label's look.
LABEL_KINDS = {"lbl-reg": "region", "lbl-reg lbl-dim": "minor", "lbl-sea": "sea"}


# World at War names these seas at every zoom. On the whole globe the name of a gulf
# would cover the land around it, so there only the oceans keep theirs.
SEA_ZOOM = 0.25
NARROW_SEAS = {"Gulf of Bothnia": 0.8}


def periods(raw: list[list[str | None]]) -> list[list[float | None]]:
    """World at War's [from, until) periods. None leaves that side open."""
    return [[None if key is None else source.key_date(key) for key in period] for period in raw]


def polity(raw: dict) -> dict:
    out = {"id": raw["id"], "name": raw["name"], "colour": raw["color"], "muted": muted_fill(raw["color"])}
    if raw.get("names"):
        # Earlier names, each held until the date given.
        out["names"] = [[source.key_date(until), name] for until, name in raw["names"]]
    if raw.get("hints"):
        # Where its own name goes, if that place is on screen.
        out["hints"] = raw["hints"]
    return out


def names(labels: dict) -> dict:
    """The labels, capitals and changes of capital in World at War's labels.json."""

    def label(raw: dict) -> dict:
        small = raw["cls"].endswith(" lbl-small")
        out = {
            "text": raw["t"], "at": raw["ll"], "kind": LABEL_KINDS[raw["cls"].removesuffix(" lbl-small")],
            "zoom": raw.get("minZoom") or (0 if raw["t"].endswith("Ocean") else NARROW_SEAS.get(raw["t"], SEA_ZOOM)), "period": periods([[raw["from"], raw["until"]]])[0],
        }
        if small:
            out["small"] = True
        if raw.get("sym"):
            out["symbol"] = raw["sym"]
        if raw.get("anchor", "middle") != "middle":
            out["anchor"] = raw["anchor"]
        return out

    changes = [{"date": source.key_date(c["key"]), "added": c["added"], "removed": c["removed"]} for c in labels["capitalTimeline"]]
    if changes != sorted(changes, key=lambda change: change["date"]):
        raise ValueError("changes of capital are not in date order")
    return {
        "labels": [label(raw) for raw in labels["labels"]],
        "capitals": [{"name": c["name"], "at": c["ll"], "polity": c["owner"], **({"role": c["role"]} if c.get("role") else {})}
                     for c in labels["capitals"]],
        "changes": changes,
    }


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
    def period(item: dict) -> list[float | None]:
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


def link(raw: dict | None) -> dict | None:
    """A step's link: to another war of the atlas, or to a page on the web."""
    if raw is None:
        return None
    inside = re.fullmatch(r"#/war/([a-z0-9-]+)(?:/(\d+))?", raw["href"])
    if inside:
        return {"text": raw["text"], "war": inside[1], "step": int(inside[2] or 1) - 1}
    return {"text": raw["text"], "url": web_address(raw["href"])}


def web_address(url: str) -> str:
    # These become links on the page, so nothing that could run as a script.
    if not re.match(r"https?://", url):
        raise ValueError(f"not a web address: {url!r}")
    return url


def step(raw: dict, keys: list[str]) -> dict:
    """One step of a war. `keys` are the date keys of every border change, in order."""
    out = {
        "title": raw["title"],
        "date": raw["date"],
        # The step's own date, for the terrain and the names, and the date its borders show.
        "name_date": source.key_date(raw["when"]),
        "border_date": source.key_date(raw["borders"]),
        "change": bisect_right(keys, raw["borders"]) - 1,
        **{key: raw[key] for key in ("body", "view")},
        # A bare year in the content is a number.
        "facts": [[str(part) for part in fact] for fact in raw["facts"]],
        "markers": [{**marker, "date": str(marker["date"])} for marker in raw["markers"]],
        "link": link(raw["link"]),
        "arrows": [{key: a[key] for key in ("side", "phase", "line", "label", "lab") if a.get(key) is not None} for a in raw["arrows"]],
        "areas": [{key: value for key, value in area.items() if value is not None} for area in raw["areas"]],
        "side_names": raw["sideNames"] or {},
        "move_names": raw["moveNames"] or {},
    }
    if raw.get("battle"):
        out["battle"] = {"name": raw["battle"]["name"], "url": web_address(raw["battle"]["url"])}
    if raw.get("outcome"):
        # The land's old owners go by their names from the end of the year before the war.
        out["outcome"] = {"before": source.key_date(raw["before"]), "changes": raw["changes"]}
    if raw.get("journey"):
        out["journey"] = raw["journey"]
    return out


def commander(raw: dict, keys: list[str]) -> dict:
    """A commander's own file. The index has their dates."""
    return {
        **{key: raw[key] for key in ("id", "name", "summary", "notes", "sources")},
        "trips": [step(trip, keys) for trip in checked_sources(raw)["trips"]],
    }


def checked_sources(raw: dict) -> dict:
    for s in raw["sources"]:
        if s.get("url"):
            web_address(s["url"])
    return raw


def step_lines(entry: dict, details: dict) -> list[list]:
    """A war's steps in short, for steps.json. `entry` is the war's line in the list of wars."""
    if len(details["steps"]) != entry["n"]:
        raise ValueError(f"{entry['id']}: {len(details['steps'])} steps in the catalogue, {entry['n']} in the list")
    return [
        [s["t"], str(s["d"]), source.key_date(s.get("w") or entry["sk"]), s.get("c"), s.get("m")]
        for s in details["steps"]
    ]


def war(raw: dict, entry: dict, keys: list[str]) -> dict:
    """`entry` is the war's line in the list of wars."""
    checked_sources(raw)
    return {
        **war_entry(entry),
        **{key: raw[key] for key in ("summary", "sides", "notes", "sources")},
        "steps": [step(s, keys) for s in raw["steps"]],
    }


def war_entry(raw: dict) -> dict:
    out = {
        "id": raw["id"],
        "name": raw["name"],
        "start": source.key_year(raw["sk"]),
        "end": None if raw.get("end") == "ongoing" else source.key_year(raw["ek"]),
        "steps": raw["n"],
        "countries": raw["countries"],
    }
    if raw.get("cm"):
        out["commanders"] = raw["cm"]
    if raw.get("ca"):
        out["circa"] = raw["ca"]
    return out


def topology(near: dict, far: dict) -> dict:
    whole = source.join_topology(near, far)
    return {
        "scale": whole["transform"]["scale"],
        "translate": whole["transform"]["translate"],
        "arcs": whole["arcs"],
        **{name: [shape(raw) for raw in whole["objects"][name]] for name in ("atoms", "world", "lakes", "rivers")},
    }


def states(record: SourceRecord, built: Path, data_dir: Path, release: str) -> list[VectorSet]:
    """`built` is the folder World at War's build wrote its data files to."""

    def read(name: str):
        return json.loads((built / name).read_text())

    release_root = data_dir / "web" / release
    folder = release_root / record.id
    borders, labels = read(source.BORDERS), read(source.LABELS)
    peoples = read(source.PEOPLES)
    regions = topology(read(source.NEAR), read(source.FAR))
    # Marshes have periods like the dated lakes, and come after them.
    regions["marshes"] = [
        {"kind": marsh["kind"], "rings": marsh["rings"], "w": len(labels["water"]) + i}
        for i, marsh in enumerate(labels["marshes"])
    ]
    # Where the atlas has shores and river arms of its own, those of today would show at every date. They keep their place in
    # the file, since the trade routes follow them, with a last entry of the list of periods that is empty.
    never = len(labels["water"]) + len(labels["marshes"])
    own = shores.regions()
    hidden = shores.replaced(regions, [region.box for region in own if region.natural_earth is None])
    hidden += shores.cut_rivers(regions, [region.box for region in own if region.cut_rivers])
    hidden += [shape_ for region in own if region.natural_earth is not None for shape_ in shores.named(regions, region)]
    for shape_ in hidden:
        shape_["w"] = never
    years = [source.key_year(key) for key in borders["keys"]]
    if years != sorted(years):
        raise ValueError("border changes are not in date order")

    changes = {}
    for bucket in borders["buckets"]["borders"]:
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
            *([[]] if hidden else []),
        ],
        "peoples": f"{record.id}/peoples.json",
        "wars": f"{record.id}/wars.json",
        "steps": f"{record.id}/steps.json",
        "states": f"{record.id}/states.json",
        # By ISO code: the middle of the country's land, and its width and height in km.
        "countries": {code: place[1:] if len(place) == 5 else None for code, place in borders["countries"].items()},
        # By ISO code: the world region World at War lists the country under, such as "europe".
        "country_regions": {code: place[0] for code, place in borders["countries"].items()},
        "commanders": [
            {"id": c["id"], "name": c["name"], "born": source.key_year(c["b"]), "died": source.key_year(c["d"]), **({"circa": c["ca"]} if c.get("ca") else {})}
            for c in borders["commanders"]
        ],
        "names": f"{record.id}/names.json",
        "treaty_lines": [
            {"name": line["name"], "inks": [line_ink(c) for c in line["colors"]],
             "periods": periods(line["periods"]), "lines": line["lines"]}
            for line in peoples["lines"]
        ],
    }
    _write(folder / "regions.json", regions)
    _write(folder / "index.json", index)
    capitals = names(labels)
    _write(folder / "names.json", capitals)
    _write(folder / "states.json", state_times.states(regions, index["polities"], years, changes, capitals))
    _write(folder / "peoples.json", [people(p) for p in peoples["peoples"]])
    for start in starts:
        _write(folder / "changes" / f"{start}.json", changes[start])

    # The files of wars and commanders that are no longer there would stay.
    for name in ("wars", "commanders"):
        shutil.rmtree(folder / name, ignore_errors=True)
    entries = read(source.WARS)
    _write(folder / "wars.json", [war_entry(entry) for entry in entries])
    for entry in entries:
        _write(folder / "wars" / f"{entry['id']}.json", war(read(source.war_file(entry["id"])), entry, borders["keys"]))
    details = {}
    for bucket in borders["buckets"]["catalogue"]:
        details |= read(source.catalogue_file(bucket))
    _write(folder / "steps.json", [step_lines(entry, details[entry["id"]]) for entry in entries])
    for entry in borders["commanders"]:
        _write(folder / "commanders" / f"{entry['id']}.json", commander(read(source.commander_file(entry["id"])), borders["keys"]))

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
        VectorSet(
            id=f"{record.id}-wars", layer="wars", title="World at War", method=WARS_METHOD,
            uncertainty=Uncertainty(state="qualitative", text="Routes, fronts and areas are approximate. The text says where sources differ."),
            attribution=ATTRIBUTION.split("; ")[0], citation=str(record.citation), legend=(), **common),
        VectorSet(
            id=f"{record.id}-names", layer="names", title="World at War", method=NAMES_METHOD,
            uncertainty=Uncertainty(state="unknown"),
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
