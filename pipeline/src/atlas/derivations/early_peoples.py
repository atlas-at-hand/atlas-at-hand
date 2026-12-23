"""Human groups and migrations before written history, from content/peoples, as files for the map.

Writes <release>/early-peoples/peoples.json in the format of World at War's (atlas.derivations.world_at_war), with two
fields more: `known_from` of a people and of each of its moves says which kinds of evidence it rests on.

`python -m atlas.derivations.early_peoples check [file] [--links]` reads the files and lists what is wrong with them.
"""

from __future__ import annotations

import json
import math
import sys
from functools import cache
from pathlib import Path
from typing import Annotated, Literal

import numpy as np
import rasterio
import rasterio.features
import yaml
from pydantic import Field, ValidationError, field_validator, model_validator

from atlas import way
from atlas.catalogue import Uncertainty, VectorSet, build_catalogue, write_vectors
from atlas.chronology import format_year
from atlas.colour import oklch_to_hex
from atlas.derivations.world_at_war import size
from atlas.handwritten import Id, Point, Source, Strict, Text, Year, missing_articles
from atlas.paths import REPO, data_dir
from atlas.sources import SourceRecord, publication_blockers
from atlas.surface import SurfaceClass

SOURCE_ID = "early-peoples"
CONTENT = REPO / "content" / "peoples"
# The atlas begins here, and World at War's peoples and states at the second.
FIRST_YEAR, WORLD_AT_WAR = -19999, -2999

Evidence = Literal["archaeology", "genetics", "language", "writing"]
Ring = Annotated[list[Point], Field(min_length=4, max_length=90)]

METHOD = (
    "Written by hand for this atlas from encyclopedia articles and archaeological literature, which each group names. "
    "The outlines are rough estimates of where finds of a culture lie, or where people of an ancestry or of related languages "
    "probably lived, and are drawn as soft marks without an edge, blurred over about 60 km. Migrations are inferred from finds, "
    "old DNA or languages, and only in a few cases from writing. Their arrows show a likely direction and not a known way. "
    "A place without a mark is not shown to have been empty."
)
UNCERTAINTY = "Outlines may be wrong by hundreds of kilometres and dates by centuries. Notes name the larger debates."
ATTRIBUTION = "Early peoples by Atlas at hand (CC BY-SA 4.0)"


class Range(Strict):
    from_: Year = Field(alias="from")
    shape: list[Ring]

    @field_validator("shape", mode="before")
    @classmethod
    def _rings(cls, value: object) -> object:
        # One ring may stand without a list around it.
        return [value] if isinstance(value, list) and value and isinstance(value[0], list) and value[0] and isinstance(value[0][0], (int, float)) else value


class Move(Strict):
    from_: Year = Field(alias="from")
    until: Year
    known_from: Annotated[list[Evidence], Field(min_length=1)]
    note: Text | None = None
    path: Annotated[list[Point], Field(min_length=2, max_length=40)]


class Group(Strict):
    id: Id
    name: Text
    kind: Literal["culture", "ancestry", "languages"]
    known_from: Annotated[list[Evidence], Field(min_length=1)]
    note: Annotated[Text, Field(max_length=1400)]
    sources: list[Source]
    ranges: Annotated[list[Range], Field(min_length=1)]
    until: Year
    moves: list[Move] = []

    @model_validator(mode="after")
    def _in_order(self) -> "Group":
        dates = [r.from_ for r in self.ranges] + [self.until]
        if any(a >= b for a, b in zip(dates, dates[1:])):
            raise ValueError("each range must begin after the one before it, and `until` after the last")
        if dates[0] < FIRST_YEAR:
            raise ValueError("the atlas begins in 20,000 BCE")
        for move in self.moves:
            if move.from_ >= move.until or move.from_ < FIRST_YEAR:
                raise ValueError("a move must begin before it ends, and not before 20,000 BCE")
        return self

    def periods(self) -> list[tuple[int, int]]:
        starts = [r.from_ for r in self.ranges]
        return list(zip(starts, [*starts[1:], self.until]))


def read(path: Path) -> tuple[list[Group], list[str]]:
    """The groups of a file, and what is wrong with the others."""
    groups, faults = [], []
    for number, raw in enumerate(yaml.safe_load(path.read_text()) or []):
        try:
            groups.append(Group.model_validate(raw))
        except ValidationError as error:
            name = raw.get("id", f"entry {number + 1}") if isinstance(raw, dict) else f"entry {number + 1}"
            faults += [f"{path.name}: {name}: {'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors()]
    return groups, faults


def everyone(paths: list[Path] | None = None) -> tuple[list[Group], list[str]]:
    groups, faults = [], []
    for path in paths or sorted(CONTENT.glob("*.yaml")):
        found, wrong = read(path)
        groups += found
        faults += wrong
    seen: set[str] = set()
    for group in groups:
        if group.id in seen:
            faults.append(f"{group.id}: used twice")
        seen.add(group.id)
    return groups, faults


@cache
def _surface(age: float) -> np.ndarray | None:
    """The classes of the ground some thousand years before 1950, in cells of ten arc-minutes, from any release."""
    for release in sorted((data_dir() / "web").glob("*/ice-7g_na-vm7-1deg"), reverse=True):
        path = release / f"{age:g}ka" / "surface-classes.tif"
        if path.exists():
            with rasterio.open(path) as raster:
                return raster.read(1)
    return None


@cache
def _land_today() -> np.ndarray | None:
    """Which of the same cells hold land today, by the finer GEBCO. The reconstruction knows no island as small as Cuba."""
    try:
        height = way.heights()
    except rasterio.errors.RasterioIOError:
        return None
    return (height.reshape(1080, height.shape[0] // 1080, 2160, height.shape[1] // 2160) > 0).any(axis=(1, 3))


def ground(rings: list[list[Point]], year: int) -> tuple[float, float] | None:
    """The shares of an area that lay under ice and under the sea in a year. None without the reconstruction's files."""
    age = min(26.0, max(0.0, (1950 - year) / 1000))
    surface = _surface(round(age * 2) / 2 if age <= 21 else round(age))
    if surface is None:
        return None
    height, width = surface.shape
    inside = np.zeros(surface.shape, bool)
    for ring in rings:
        line = unwrapped(ring)
        for turn in (-360, 0, 360):
            shape = {"type": "Polygon", "coordinates": [[(lon + turn, lat) for lon, lat in line]]}
            inside ^= rasterio.features.rasterize([shape], surface.shape, transform=rasterio.transform.from_bounds(-180, -90, 180, 90, width, height)).astype(bool)
    weight = np.cos(np.radians(np.linspace(90, -90, height, endpoint=False)))[:, None] * inside
    total = weight.sum()
    if not total:
        return 0.0, 0.0
    ice = np.isin(surface, (SurfaceClass.GROUNDED_ICE, SurfaceClass.FLOATING_ICE))
    sea = surface == SurfaceClass.OCEAN
    if (land := _land_today()) is not None:
        sea &= ~land
    return float((weight * ice).sum() / total), float((weight * sea).sum() / total)


def unwrapped(ring: list[Point]) -> list[Point]:
    """The points with no jump at 180 degrees."""
    out, last = [], ring[0][0]
    for lon, lat in ring:
        last += (lon - last + 540) % 360 - 180
        out.append((last, lat))
    return [*out, out[0]]


def misplaced(group: Group) -> list[str]:
    """Areas on ice, or mostly in the sea, at their beginning or their end."""
    out = []
    for area, (first, last) in zip(group.ranges, group.periods()):
        for year in dict.fromkeys((first, last - 1)):
            if (shares := ground(area.shape, year)) is None:
                continue
            ice, sea = shares
            if ice > 0.1:
                out.append(f"{group.id}: {ice:.0%} of its area lies on ice in {format_year(year)}")
            if sea > 0.6:
                out.append(f"{group.id}: {sea:.0%} of its area lies in the sea in {format_year(year)}")
    return out


def _middle(group: Group) -> np.ndarray:
    points = np.radians(np.array([p for r in group.ranges for ring in r.shape for p in ring]))
    lon, lat = points.T
    middle = np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]).mean(axis=1)
    return middle / (np.linalg.norm(middle) or 1)


HUES = 14


def hues(groups: list[Group]) -> dict[str, float]:
    """A hue for each, as far as possible from those of groups that live near it at the same time."""
    given: dict[str, float] = {}
    middles = {g.id: _middle(g) for g in groups}
    ordered = sorted(groups, key=lambda g: (g.ranges[0].from_, g.id))
    for group in ordered:
        rivals = []
        for other in ordered:
            if other.id in given and other.ranges[0].from_ < group.until + 500 and group.ranges[0].from_ < other.until + 500:
                away = math.acos(max(-1.0, min(1.0, float(middles[group.id] @ middles[other.id]))))
                rivals.append((given[other.id], 1 / (0.05 + away)))
        start = sum(map(ord, group.id)) % HUES

        def clash(hue: float) -> float:
            return sum(near * (1 - min(abs(hue - h), 360 - abs(hue - h)) / 180) ** 2 for h, near in rivals)

        given[group.id] = min(((start + i) % HUES * 360 / HUES for i in range(HUES)), key=lambda hue: (round(clash(hue), 6)))
    return given


def written(group: Group, hue: float) -> dict:
    return {
        "name": group.name, "note": group.note, "sources": [source.title for source in group.sources],
        "kind": group.kind, "known_from": group.known_from,
        "colour": oklch_to_hex(0.74, 0.1, hue), "ink": oklch_to_hex(0.42, 0.1, hue),
        "ranges": [{"period": [first, last], "size": round(size(area.shape), 5), "rings": area.shape}
                   for area, (first, last) in zip(group.ranges, group.periods())],
        "moves": [{"period": [m.from_, m.until], "path": m.path, "known_from": m.known_from, **({"note": m.note} if m.note else {})} for m in group.moves],
    }


def peoples(record: SourceRecord, _files, data: Path, release: str) -> list[VectorSet]:
    groups, faults = everyone()
    if faults:
        raise ValueError("content/peoples has faults:\n" + "\n".join(faults))
    root = data / "web" / release
    colours = hues(groups)
    path = root / SOURCE_ID / "peoples.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps([written(g, colours[g.id]) for g in groups], ensure_ascii=False, separators=(",", ":")))
    product = VectorSet(
        id=SOURCE_ID, layer="peoples", title="Early peoples", source_id=record.id, evidence_class="derived_estimate", method=METHOD,
        uncertainty=Uncertainty(state="qualitative", text=UNCERTAINTY), attribution=ATTRIBUTION, citation=str(record.citation),
        publishable=not publication_blockers(record), first_year=FIRST_YEAR, last_year=max(g.until for g in groups) - 1,
        legend=(), index=f"{SOURCE_ID}/peoples.json",
    )
    write_vectors(root, product)
    build_catalogue(root)
    print(f"{len(groups)} groups, {sum(len(g.moves) for g in groups)} migrations")
    return [product]


STEPS = {"peoples": peoples}


def main(arguments: list[str]) -> int:
    if arguments[:1] != ["check"]:
        print(__doc__)
        return 2
    names = [a for a in arguments[1:] if not a.startswith("--")]
    groups, faults = everyone([CONTENT / Path(name).name for name in names] or None)
    faults += [line for group in groups for line in misplaced(group)]
    if "--links" in arguments:
        faults += [f"Wikipedia has no article {title!r}" for title in missing_articles(s for g in groups for s in g.sources)]
    print("\n".join([*faults, f"{len(groups)} groups, {sum(len(g.moves) for g in groups)} migrations, {len(faults)} faults"]))
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
