"""London's hand-written landmarks, squares, walls and waters put into a London that was derived before.

    uv run python -m atlas.derivations.london.amend <release> --from <release> [--new <name>...]

The sources of London's houses are not on every computer, and OpenStreetMap's extract of one day cannot be fetched again. This
reads the houses and the heights back from the London of the release `--from` and writes them again to the other release
with what content/london says now: the landmarks, with the ground cleared for those that are new or changed, the squares,
the walls, the water of each age, the names, the stages and the texts. `--new` names villages and gardens of
content/london that the older London does not have, since its files do not tell. It needs OpenStreetMap's features in
data/derived, which any earlier derivation left there.

What it cannot do: houses that an older landmark had cleared do not come back, the ground is not made level under new
landmarks. For those, derive London again.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import shapely
from PIL import Image

from atlas.derivations import city
from atlas.derivations.city import buildings, ground, landmarks, place, shores
from atlas.derivations.city.revise import alike
from atlas.derivations.london import ATTRIBUTION, LATER, METHOD, UNCERTAINTY, _along_names, areas, off, paved, trees, waters
from atlas.derivations.paris.fabric import villages
from atlas.importers import osm_london
from atlas.paths import data_dir

Land = list[tuple[shapely.Geometry, int, int]]


def changed(entries: list[dict], marks: list[dict], old: list[dict], land: Land) -> tuple[list[dict], Land, list[str]]:
    """The landmarks for the index, the land of those that differ from the `old` ones, and their ids. `land` has a row for
    each phase of each landmark, in their order. A landmark that says the same keeps its height."""
    before, out, taken, ids, at = {m["id"]: m for m in old}, [], [], [], 0
    for entry, mark in zip(entries, marks, strict=True):
        rows = land[at:at + len(entry["phases"])]
        at += len(entry["phases"])
        same = before.get(mark["id"])
        # The index holds what JSON makes of it.
        plain = json.loads(json.dumps(mark))
        if same and alike({**plain, "at": plain["at"][:2]}, {**same, "at": same["at"][:2]}):
            out.append(same)
        else:
            out.append(plain)
            taken += rows
            ids.append(mark["id"])
    return out, taken, ids


def without(planted: np.ndarray, land: Land) -> np.ndarray:
    """The trees that stand in none of the areas in any of their years."""
    points, keep = shapely.points(planted[:, :2]), np.ones(len(planted), bool)
    for shape, start, end in land:
        shapely.prepare(shape)
        keep &= ~(shapely.contains(shape, points) & (planted[:, 4] < end) & (start < planted[:, 5]))
    return planted[keep]


def streets(ways: list[dict], drawn: list[dict], squares: list[dict]) -> list[dict]:
    """The ways of an index with the hand-drawn streets of today's content in place of its own, and the streets before them
    kept off the squares. The hand-drawn ones stand there in one row (london/__init__.py), which runs from the first to the
    last that is still the same."""
    same = [i for i, way in enumerate(ways) if way in drawn]
    if not same or same[-1] - same[0] > 2 * len(drawn):
        raise ValueError("the hand-drawn streets of the older city cannot be told from its others")
    return [*off(ways[:same[0]], squares), *drawn, *ways[same[-1] + 1:]]


def _cover(folder: Path, name: str, houses: list, squares: Land) -> np.ndarray:
    ground.write_cover(folder / name, houses, squares, later=LATER)
    pixels = np.asarray(Image.open(folder / name))
    (folder / name).unlink()
    return pixels


def amend(source: Path, root: Path, new: list[str]) -> None:
    """`source` and `root` are the folders of the two releases."""
    data, folder = data_dir(), root / "london"
    index = json.loads((source / "london" / "index.json").read_text())
    geography, entries = place.content("geography"), place.content("landmarks")
    named = {e["name"] for key in ("villages", "gardens") for e in geography[key]}
    if unknown := set(new) - named:
        raise SystemExit(f"content/london has no village or garden {', '.join(sorted(unknown))}")
    features = city.osm(data, osm_london.SOURCE_ID, osm_london.FILE)
    lakes, _, _ = city.land(features)
    inland = [*lakes, *waters.docks(features)]
    river = waters.rivers(features)
    water = waters.waters(features, geography, river, inland)
    heights = ground.read_heights(source / "london")

    marks, land, _ = landmarks.landmarks(entries, features, heights)
    marks, taken, ids = changed(entries, marks, index["landmarks"], land)
    print(f"landmarks: {', '.join(ids) or 'nothing'} changed")
    lines = landmarks.lines(geography, features, heights, river)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]
    squares, ditches = areas(geography["squares"]), areas([d for d in geography["dug"] if "area" in d])

    was, planted = buildings.read(source, index["tiles"])
    before = _cover(folder, "cover-was.webp", was, [])
    first = water.before(water.years[0])
    town = shapely.union_all([place.area(a) for g in geography["growth"] if place.year(g["year"]) <= 1746 for a in g["areas"]])
    spots = np.array([p for b in was if b.end == place.NOW and b.start < 1860 for p in [b.shape.centroid.coords[0]] if np.hypot(*p) > 2500])
    found = villages([v for v in geography["villages"] if v["name"] in new], spots, shapely.union_all([first, town]))
    found = landmarks.replaced(landmarks.cleared(found, [*squares, *strips]), was)
    houses = landmarks.cleared([*was, *found], [*taken, *squares, *strips, *ditches])
    print(f"{len(was):,} houses before, {len(found):,} in new villages, {len(houses):,} now")

    # The tiles do not say which houses stood in grass, so only what changed goes into the picture of the covered ground.
    after = _cover(folder, "cover-now.webp", houses, areas(paved(geography["squares"])))
    cover = np.where((before != after).any(axis=2, keepdims=True), after, np.asarray(Image.open(source / "london" / "cover.webp")))
    ground._save(folder / "cover.webp", cover.astype(np.uint8))

    planted = np.vstack([without(planted, [*taken, *ditches]), trees.gardens([g for g in geography["gardens"] if g["name"] in new], shapely.union_all([first, *inland]), houses + city.taken_land(land))])
    drawn = json.loads(json.dumps(city.streets(_along_names(geography["streets"], features), water.before(900))))
    index |= {
        "ways": streets(index["ways"], drawn, geography["squares"]),
        "tiles": [{**t, "path": f"london/tiles/{t['path']}"} for t in buildings.write(folder / "tiles", houses, planted, heights)],
        "landmarks": marks, "lines": json.loads(json.dumps(lines)), "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
        "shores": shores.write(folder, water), "method": METHOD, "uncertainty": UNCERTAINTY, "attribution": ATTRIBUTION,
        "stages": [{**s, "year": place.year(s["year"])} for s in place.content("stages")],
        "population": [{**p, "year": place.year(p["year"])} for p in place.content("population")],
    }
    index["cover_half"] = ground.write_half(root, index["cover"], "codes")
    halves = {path: ground.write_half(root, path, "distances") for path in sorted({s["path"] for s in index["shores"]})}
    index["shores"] = [{**s, "half": halves[s["path"]]} for s in index["shores"]]
    (folder / "index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")))


def main(arguments: list[str]) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("release")
    parser.add_argument("--from", dest="source", required=True)
    parser.add_argument("--new", nargs="*", default=[])
    asked = parser.parse_args(arguments)
    source, root = (data_dir() / "web" / name for name in (asked.source, asked.release))
    if source.resolve() == root.resolve():
        sys.exit("give another release to read from, since a second run would add the new houses again")
    if (root / "manifest.json").exists():
        sys.exit(f"{asked.release} has a manifest, so it may be published already: make a new release")
    if not (root / "london").exists():
        shutil.copytree(source / "london", root / "london")
    with place.visit(place.LONDON):
        amend(source, root, asked.new)


if __name__ == "__main__":
    main(sys.argv[1:])
