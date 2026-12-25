"""Corrections to landmarks in a city whose sources are on another computer, or no longer to be had.

    uv run python -m atlas.derivations.city.revise <release> [city...] [--write]

It compares the landmarks of content/<city> with those in a release's index, and names each that differs. With --write
it puts the new texts, years and shapes into the index, which must not be published yet. Everything else stays: the
place, the height of the ground, and the houses and trees around. So a landmark that moved, that is new, or that takes
other land than before needs the whole city derived again, and is refused.
"""

from __future__ import annotations

import json
import sys

import shapely

from atlas.derivations.city import place
from atlas.derivations.city.landmarks import described, footprint
from atlas.paths import data_dir

# Their own code changes landmarks after reading them (tokyo/early.py, varanasi/__init__.py), so they are derived again.
RESHAPED = ("tokyo", "varanasi")
# Metres by which the land of a landmark may differ and still be the same.
SAME = 2.0
# Metres that the rounding of a place may move what is measured from it.
ROUNDED = 0.25


def revised(entries: list[dict], marks: list[dict]) -> tuple[list[dict], list[str], list[str]]:
    """The landmarks of an index with the texts, years and shapes of the content, the ids that changed, and what cannot be done here."""
    out, changed, refused = [], [], []
    written = {entry["id"]: entry for entry in entries}
    refused += [f"{i}: new" for i in written.keys() - {mark["id"] for mark in marks}]
    for mark in marks:
        entry = written.get(mark["id"])
        if entry is None:
            refused.append(f"{mark['id']}: gone from the content")
            continue
        x, y, _ = mark["at"]
        outline = _outline(mark)
        if (kind := entry["shape"].get("kind")) in (None, "bastions", "conca") or (kind in ("outline", "facade") and outline is None):
            # The derivation makes their shapes from the map, the ground or another entry.
            new = {**mark, "name": entry["name"], "built": entry["built"], "text": entry["text"]}
        else:
            new = {**{k: v for k, v in mark.items() if k != "earlier"}, "name": entry["name"], **json.loads(json.dumps(described(entry, x, y, outline)))}
        moved = "at" in entry and max(abs(a - b) for a, b in zip(place.spot(entry["at"]), (x, y))) > 0.1
        if alike(new, mark) and not moved:
            out.append(mark)
            continue
        before, after = (_land(m, x, y, outline) for m in (mark, new))
        if moved:
            refused.append(f"{mark['id']}: moved")
        elif not after.buffer(-SAME).within(before):
            refused.append(f"{mark['id']}: takes more land")
        else:
            changed.append(mark["id"])
        out.append(new)
    return out, changed, refused


def alike(a, b) -> bool:
    """Whether two parts of an index say the same. Its places are rounded, so what is measured from them differs a little."""
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(alike(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(map(alike, a, b))
    if isinstance(a, float) and isinstance(b, float):
        return abs(a - b) < ROUNDED
    return a == b


def _outline(mark: dict):
    x, y, _ = mark["at"]
    parts = [[[(x + a, y + b) for a, b in ring] for ring in part] for part in mark.get("outline", [])]
    return shapely.union_all([shapely.Polygon(rings[0], rings[1:]) for rings in parts]) if parts else None


def _land(mark: dict, x: float, y: float, outline):
    return shapely.union_all([footprint(p.get("shape", mark["shape"]), p["look"], x, y, mark["turn"], outline) for p in mark["phases"]])


def main(arguments: list[str]) -> int:
    release, *names = [a for a in arguments if a != "--write"]
    write, wrong = "--write" in arguments, 0
    root = data_dir() / "web" / release
    if write and (root / "manifest.json").exists():
        sys.exit(f"{release} has a manifest, so it may be published already: make a new release")
    for city in place.CITIES:
        path = root / city.id / "index.json"
        if city.id in RESHAPED or (names and city.id not in names) or not path.exists():
            continue
        with place.visit(city):
            index = json.loads(path.read_text())
            marks, changed, refused = revised(place.content("landmarks"), index["landmarks"])
        wrong += len(refused)
        if changed or refused:
            print(f"{city.id}: {', '.join(changed) or 'nothing'}{' changed' if write and not refused else ' differs'}", *(f"  cannot do {r}" for r in refused), sep="\n")
        if write and changed and not refused:
            path.write_text(json.dumps({**index, "landmarks": marks}, ensure_ascii=False, separators=(",", ":")))
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
