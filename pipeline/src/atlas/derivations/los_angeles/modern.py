"""Today's buildings of Los Angeles, with the years they were built.

Outlines, heights and years come from OpenStreetMap, into which the county's outlines of 2014 were imported in 2016 and
2017 with the height its laser scans gave and the year the assessor's roll gives. Nine in ten buildings have a year. A
building without one takes the year the city reached its street block (fabric.py), or else one from satellites
(city/built.py). Garages, sheds and, far from the middle, the smallest outbuildings are left out, which keeps the
city's files small.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, Outline, dice, number, started
from atlas.derivations.mexico_city.work import spread
from atlas.importers.osm import Feature

# Left out: what is not a house, or so small that it is an outbuilding.
LEAVE = {"garage", "garages", "carport", "shed", "roof", "construction", "ruins", "static_caravan", "houseboat", "hut", "kiosk", "toilets",
         "service", "container", "cabin", "guardhouse", "greenhouse", "bridge", "parking"}
# Further out, outlines lose the corners that do not show and outbuildings are left out: metres from the middle, the
# tolerance of the outline in metres, and the smallest area in square metres, of most buildings and of houses.
DETAIL = ((place.INNER, 0.45, 30, 30), (6_000, 0.6, 60, 50), (9_000, 0.9, 100, 65), (99_000, 1.3, 120, 70))
# Below this many square metres, a house beyond the finer ground that is nearly a box is drawn as one.
BOXED = 500
# The assessor's roll gives no years before this one that can be trusted: older ones are placeholders.
TRUSTED = 1870
# Before 1957 the city allowed no building higher than 150 feet, about 46 metres, but City Hall.
LIMIT = 1957
TOWER = 46
# The earliest year for a building of unknown year taller than so many metres.
EARLIEST = ((TOWER, LIMIT), (22, 1900), (11, 1880))
# Uses of houses, as the import tagged them.
HOMES = HOUSES | {"residential"}


def outlines(features: list[Feature], taken: set[str]) -> list[Outline]:
    """Today's buildings but sheds, garages, outbuildings and the landmarks', cleaned in many processes at once."""
    jobs = [f for f in features if f.tags.get("building") and f.tags["building"] not in today.LEAVE and f.tags["building"] not in LEAVE
            and f.id not in taken and f.shape.geom_type.endswith("Polygon") and f.tags.get("location") != "underground"
            and not f.tags.get("layer", "").startswith("-")]
    size = -(-len(jobs) // 96)
    return [row for part in spread(lambda i: _cleaned(jobs[i * size:(i + 1) * size]), 96) for row in part]


def _cleaned(features: list[Feature]) -> list[Outline]:
    out = []
    for feature in features:
        for part, shape in enumerate(shapely.get_parts(place.plane(feature.shape))):
            middle = shape.centroid
            far = max(abs(middle.x), abs(middle.y))
            if far > place.HALF * 0.985:
                continue
            tolerance, smallest, homes = next((t, s, h) for reach, t, s, h in DETAIL if far < reach)
            if feature.tags["building"] in ("house", "detached"):
                # Small houses are whole neighbourhoods, such as Watts; small outlines of other uses are mostly
                # back houses, sheds and stalls.
                smallest = homes
            if shape.area < smallest:
                continue
            outline = clean(shape, tolerance)
            if outline is not None and far > place.INNER and outline.area < BOXED and not outline.interiors:
                # A small house far out that is nearly a box is drawn as one, which halves its corners.
                box = outline.minimum_rotated_rectangle
                if outline.area > 0.8 * box.area:
                    outline = shapely.geometry.polygon.orient(box)
            if outline is not None and outline.area >= smallest * 0.8:
                out.append(Outline(f"{feature.id}.{part}", feature.tags, outline, middle))
    return out


def years(rows: list[Outline]) -> np.ndarray:
    """The assessor's year of each building, or 0 where it has none that can be trusted."""
    out = np.zeros(len(rows), int)
    for i, row in enumerate(rows):
        year = started(row.tags, dice(row.name))
        if year is not None and TRUSTED <= year <= 2026:
            out[i] = year
    return out


def buildings(rows: list[Outline], known: np.ndarray, reached: np.ndarray, data_dir: Path, zones: dict) -> list[Building]:
    """Today's buildings from their years: the assessor's, else the year the city reached their block (0 where it did not
    by the last outline), else one from satellites."""
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    core = shapely.prepared.prep(zones["core"])
    in_core = np.array([core.contains(r.middle) for r in rows])
    size = -(-len(rows) // 96)

    def part(n: int) -> list[Building]:
        span = range(n * size, min((n + 1) * size, len(rows)))
        return [_building(rows[i], int(known[i]), int(reached[i]), int(seen[i]), float(mean[i]), bool(in_core[i])) for i in span]

    return [b for found in spread(part, 96) for b in found]


def _building(row: Outline, known: int, reached: int, seen: int, usual: float, core: bool) -> Building:
    own = dice(row.name)
    year = known
    tall = _tall(row.tags)
    if not year:
        if reached:
            # Most went up within a generation of the city reaching their block, and some much later.
            late = reached + 25 < 2020 and own.random() >= 0.6
            year = int(own.integers(reached + 25, 2022)) if late else reached + int(own.integers(0, 25))
            # Satellites see what was built since 1975, which in the old town is most of what has no year.
            if seen >= 1980 and (tall > 12 or row.shape.area > 600):
                year = max(year, seen)
        else:
            year = seen
        # Nothing tall stood before its time: offices of brick from the 1880s, steel frames from about 1900.
        year = max(year, next((y for h, y in EARLIEST if tall > h), 0) + int(own.integers(0, 10)))
        year = min(year, 2024)
    if tall > TOWER + 8 and year < LIMIT:
        year = LIMIT + int(own.integers(1, 15))
    kind, height, pitch = looks(row, year, usual, core, own)
    building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
    if pitch and row.shape.area < 3000:
        building = roofed(building, pitch)
        # The county measured houses to the ridge.
        building.height = max(building.height - building.rise * 0.9, 2.7)
    return building


def _tall(tags: dict) -> float:
    """The height the county or the floors give, or 0."""
    levels, tagged = number(tags.get("building:levels")), number(tags.get("height"))
    if tagged and 2 < tagged < 400:
        return tagged
    return levels * 3.3 + 1 if levels and levels < 80 else 0.0


def looks(row: Outline, year: int, usual: float, core: bool, rng: np.random.Generator) -> tuple[str, float, float]:
    """A kind, a height and the pitch of the roof, or 0 for a flat one. The county's height wins over floors, and floors
    over the mean of the hectare."""
    tags, use, area = row.tags, row.tags["building"], row.shape.area
    levels, tagged = number(tags.get("building:levels")), number(tags.get("height"))
    home = use in HOMES or (use == "yes" and area < 220)
    height = float(np.clip((usual or 6) * rng.uniform(0.8, 1.25), 3.5, 40))
    if levels and levels < 80:
        height = levels * 3.3 + 1
    if tagged and 2 < tagged < 400:
        height = tagged
    if home and area < 400:
        height = min(height, 14)
    if use in CHURCHES:
        return "church", min(height, 8 + area**0.5 * 0.4), 0.9
    if use in HALLS or (area > 2500 and height < 22 and use in ("yes", "industrial", "commercial", "retail", "school", "hospital", "university",
                                                                  "college", "office", "factory", "warehouse")):
        return "hall", height, 0.0
    if home and area < 400:
        if year < 1906:
            # Houses of painted boards, Queen Anne and Eastlake, under steep roofs.
            return "pastel", height, 0.9
        if year < 1923:
            # Craftsman bungalows of shingles and boards under low roofs.
            return "wooden", height, 0.45
        if year < 1942:
            # Spanish Colonial Revival: white stucco under red tiles, and some flat roofs behind parapets.
            return "whitewashed", height, 0.4 if rng.random() < 0.75 else 0.0
        if year < 1976:
            # Ranch houses and their kin, stucco under low roofs of grey shingles.
            return "jutaku", height, 0.3 if rng.random() < 0.8 else 0.0
        return ("whitewashed" if rng.random() < 0.5 else "jutaku"), height, 0.35 if rng.random() < 0.85 else 0.0
    if height > TOWER and year >= LIMIT:
        return ("glass" if year > 1980 or rng.random() < 0.5 else "slab"), height, 0.0
    if year < 1933:
        if core or height > 18:
            # Offices, hotels and stores of brick and terra cotta.
            return ("portland" if rng.random() < 0.6 else "redbrick"), height, 0.0
        return ("plastered" if rng.random() < 0.65 else "redbrick"), height, 0.0
    if year < 1957:
        return ("plastered" if height < 16 else "flats"), height, 0.0
    if year < 1980:
        # Stucco boxes of flats over their parking, and towers of concrete.
        return ("painted" if height < 16 else "slab"), height, 0.0
    return ("flats" if height < 30 or rng.random() < 0.5 else "glass"), height, 0.0
