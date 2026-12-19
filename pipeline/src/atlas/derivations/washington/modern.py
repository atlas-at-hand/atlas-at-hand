"""Today's buildings of Washington: outlines from OpenStreetMap, with years from the DC Historic Preservation Office.

Inside the District most buildings have a record of the year they were built, mostly from the permits of 1877 to 1949
(importers/dc_historic_buildings.py). A year that comes from an old map or directory is that of the first one that
shows the building, so it is spread over the years before it. A building without a record that stands in the city of
1876 (`growth` in content/washington/geography.yaml) is older than the permits, and gets a year between the city's
arrival and 1876. Elsewhere, and in Virginia and Maryland, the year comes from the suburbs drawn by hand (`later`) or
from satellites (city/built.py). Rows of alike houses outside the middle are joined as London's are.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations import city
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import Growth
from atlas.derivations.london import modern as london
from atlas.derivations.washington import fabric
from atlas.importers import dc_historic_buildings
from atlas.importers.osm import Feature

# Sheds, garages and kiosks are left out, and so is anything smaller than this many square metres.
SMALLEST = 26
# Beyond so many metres from the middle, where untagged garages fill the suburbs' yards, outlines smaller than so many
# square metres are left out too, to keep the folder small.
OUTER = (6000, 45)
# Years from maps and directories stand for the first one that shows a building.
FROM_MAPS = ("Hopkins", "Faetz", "Boschke", "Baist", "Sanborn", "Assessment of Georgetown", "IPS")
# The permits begin in this year, so a building of the old city without one is older.
PERMITS = 1877
# A building at least this tall, built after the first year, is an office or a block of flats of the age of towers.
TALL = (1955, 30)
# Satellites saw the ground built from 1975 on, and a later year from them is trusted over the suburbs drawn by hand.
SATELLITES = 1980
# A building of the old city without a record, larger than this many square metres or taller than this many metres,
# belongs to the government, and was built in these years.
FEDERAL = (2500, 25, (1900, 1966))
# The District's boundary in OpenStreetMap.
DISTRICT = "r162069"


@dataclass
class Known:
    """What the District's records say of each of today's outlines: the year or 0, how many storeys, what kind of house."""

    years: np.ndarray
    storeys: np.ndarray
    houses: list[str]
    materials: list[str]
    purposes: list[str]


def _records(data_dir: Path, shapes: np.ndarray) -> Known:
    """The record that overlaps each outline most, if it overlaps half of either."""
    lock = city.lock(dc_historic_buildings.SOURCE_ID)
    kept = data_dir / "derived" / f"washington-records-{lock.files[0].sha256[:12]}.npz"
    if not kept.exists():
        rows = list(dc_historic_buildings.read(lock, data_dir))
        (west, east), (south, north) = place.to_globe([-place.HALF, place.HALF], [-place.HALF, place.HALF])
        window = shapely.box(west, south, east, north)
        rows = [r for r in rows if r.shape.intersects(window)]
        planes = np.array([shapely.make_valid(place.plane(r.shape)) for r in rows], dtype=object)
        stated = [(r.year, r.source) for r in rows]
        kept.parent.mkdir(parents=True, exist_ok=True)
        wkb = shapely.to_wkb(planes).tolist()
        # The outlines as one string of bytes and their lengths, since arrays of objects need pickle to load.
        np.savez_compressed(kept, wkb=np.frombuffer(b"".join(wkb), np.uint8), sizes=np.array([len(w) for w in wkb]), year=np.array([y for y, _ in stated]), mapped=np.array([any(m in s for m in FROM_MAPS) for _, s in stated]),
                            storeys=np.array([r.stories for r in rows]), house=np.array([r.house for r in rows]), material=np.array([r.material for r in rows]),
                            purpose=np.array([r.purpose for r in rows]))
    with np.load(kept) as data:
        rows = {k: data[k] for k in data.files}
    ends = np.cumsum(rows["sizes"])
    planes = shapely.from_wkb(np.array([rows["wkb"][e - n:e].tobytes() for e, n in zip(ends, rows["sizes"], strict=True)], dtype=object))
    outline, record = shapely.STRtree(planes).query(shapes, predicate="intersects")
    overlap = shapely.area(shapely.intersection(shapes[outline], planes[record]))
    share = overlap / np.minimum(shapely.area(shapes[outline]), np.maximum(shapely.area(planes[record]), 1))
    good = share > 0.5
    outline, record, overlap = outline[good], record[good], overlap[good]
    best = np.full(len(shapes), -1)
    most = np.zeros(len(shapes))
    for o, r, a in zip(outline.tolist(), record.tolist(), overlap.tolist(), strict=True):
        if a > most[o]:
            best[o], most[o] = r, a
    has = best >= 0
    years = np.zeros(len(shapes), int)
    years[has] = rows["year"][best[has]]
    # A year from a map is negative until it is spread out.
    years[has & (rows["mapped"][best.clip(0)])] *= -1
    pick = lambda name: [str(rows[name][b]) if b >= 0 else "" for b in best.tolist()]  # noqa: E731
    storeys = np.where(has, rows["storeys"][best.clip(0)], 0)
    return Known(years, storeys, pick("house"), pick("material"), pick("purpose"))


def houses(features: list[Feature], taken: set[str], geography: dict, data_dir: Path, fixed: dict[str, int], seed: int = 1791) -> tuple[list[london.House], list[dict]]:
    """Today's buildings with their years and heights, and what the records say of their kind."""
    found = [o for o in today.outlines(features, taken) if o.tags["building"] not in today.SMALL
             and o.shape.area >= (SMALLEST if np.hypot(*o.middle.coords[0]) < OUTER[0] else OUTER[1])]
    shapes = np.array([o.shape for o in found], dtype=object)
    spots = shapely.get_coordinates(shapely.centroid(shapes))
    known = _records(data_dir, shapes)
    district = shapely.union_all([place.plane(f.shape) for f in features if f.id == DISTRICT and f.shape.geom_type.endswith("Polygon")])
    inside = shapely.contains_xy(district, *spots.T)
    rng = np.random.default_rng(seed)
    reached_at, _ = fabric.Reach(geography["growth"], geography["ribbons"]).years(spots)
    growth = Growth(geography["growth"], rng, before=30)
    later = Growth(geography["later"], rng, before=20)
    seen = built.years(built.shares(data_dir, *spots.T), np.array([today.dice(o.name).random() for o in found]))
    usual = built.heights(data_dir, *spots.T)
    old = prep(shapely.union_all([place.area(a) for g in geography["growth"] if place.year(g["year"]) < PERMITS for a in g["areas"]]))
    out, looks = [], []
    for i, outline in enumerate(found):
        own = today.dice(outline.name)
        year = fixed.get(outline.name.split(".")[0]) or today.started(outline.tags, own)
        stated = int(known.years[i])
        if year is None and stated > 0:
            # A permit was given before building began.
            year = stated + int(own.integers(0, 2))
        elif year is None and stated < 0:
            # The first map that shows it: some time before, but not before the city reached the place.
            reached = int(reached_at[i]) if np.isfinite(reached_at[i]) else later.year(outline.middle) or -stated - 30
            year = int(own.integers(min(max(reached, -stated - 45), -stated - 1), -stated + 1))
        elif year is None and inside[i] and old.contains(outline.middle) and (outline.shape.area > FEDERAL[0] or (today.number(outline.tags.get("height")) or 0) >= FEDERAL[1]):
            # A large building of the old city without a record is most often the government's, which needed no permit.
            year = int(seen[i]) if seen[i] > SATELLITES else int(own.integers(*FEDERAL[2]))
        elif year is None and inside[i] and old.contains(outline.middle):
            reached = int(reached_at[i]) if np.isfinite(reached_at[i]) else 1850
            year = int(own.integers(min(reached, PERMITS - 2), PERMITS - 1))
        elif year is None and seen[i] > SATELLITES:
            year = int(seen[i])
        elif year is None:
            year = later.year(outline.middle) or growth.year(outline.middle) or int(seen[i])
        height = today.number(outline.tags.get("height")) or (today.number(outline.tags.get("building:levels")) or known.storeys[i]) * 3.2 + 1.2
        if height >= TALL[1] and year < TALL[0] and stated == 0:
            # Towers came after the 1950s, outside the old city whose height limit kept them low.
            year = int(own.integers(TALL[0], max(TALL[0] + 1, int(seen[i]) + 1)))
        out.append(london.House(outline.name, outline.tags, outline.shape, *spots[i].tolist(), int(year), float(height) if height > 2.5 else 0.0, False))
        looks.append({"house": known.houses[i], "material": known.materials[i], "purpose": known.purposes[i], "usual": float(usual[i])})
    return out, looks


def look(house: london.House, record: dict, rng: np.random.Generator) -> tuple[str, str, float]:
    """A kind, how its roof is, and its height where nobody measured it."""
    area, year, use = house.shape.area, house.start, house.tags["building"]
    row = record["house"] in ("rowhouse", "attached") or (use in ("terrace", "townhouse") or (use in ("house", "residential", "yes") and area < 110))
    home = use in today.HOUSES or record["purpose"] == "dwelling" or area < 200
    flats = record["purpose"] in ("apartment", "flat") or use in ("apartments", "residential") and area > 400
    height = house.height or (8.5 if row else 7.5 if home else 9 if use in today.HALLS else max(record["usual"] * 1.4, 11.0)) + float(rng.uniform(-1, 1))
    central = np.hypot(house.x, house.y) < 3500
    if use in today.CHURCHES:
        return "church", "sloped", max(height, 10)
    if (area > 1200 and height < 12 and not flats) or use in ("industrial", "warehouse", "hangar", "greenhouse", "parking") or height < 3.4:
        return "hall", "flat", height
    if height >= TALL[1] and year >= TALL[0]:
        return ("glass" if year > 1985 and rng.random() < 0.6 else "slab" if rng.random() < 0.5 else "portland"), "flat", height
    if area > 2500 and year < 1950:
        # The offices and halls of the government of the 1900s to 1940s, of limestone.
        return "portland", "flat", height
    if record["material"] == "frame" or (home and not row and year < 1940 and rng.random() < 0.35):
        return "wooden", "sloped", min(height, 11)
    if row:
        if year < 1850:
            return "georgian", "sloped", height
        # Washington's rows of brick have flat roofs behind their fronts.
        return "victorian", "flat" if year > 1870 or rng.random() < 0.5 else "sloped", height
    if flats or area > 700:
        if year < 1955:
            return "council", "flat", height
        return ("slab" if rng.random() < 0.5 else "council"), "flat", height
    if central and area > 300:
        return ("portland" if year < 1960 else "slab"), "flat", height
    return "semi", "sloped" if year < 1990 or rng.random() < 0.7 else "flat", height


def buildings(found: list[london.House], records: list[dict]) -> list[Building]:
    """Everything that stands today. Alike houses that touch, outside the middle, are drawn as one."""
    looks = [look(h, r, today.dice(h.name + "look")) for h, r in zip(found, records, strict=True)]
    out = []
    for group in london._joined(found, looks):
        first = found[group[0]]
        kind, roof, _ = looks[group[0]]
        height = float(np.median([looks[i][2] for i in group]))
        out += london._drawn_as(london._outline([found[i].shape for i in group], far=np.hypot(first.x, first.y) > london.MIDDLE), kind, roof, height, first)
    return out
