"""Biscayne Bay in every age: the shores before the dredgers came, the islands they made, and the canals.

Today's water is OpenStreetMap's. The shores of 1928, 1935, 1945 and 1973 are those of the government's surveys
(content/miami/surveys.yaml). For the years between and before them, content/miami/geography.yaml says which survey an
age starts from, from when each island and fill was land, and until when each canal and cut was still land. A survey
says nothing about inland lakes and canals beyond the boats' reach, so those take a year from `dug`.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters, without_specks

# Two surveys draw one shore a few metres apart. Strips narrower than this many metres are not a change.
SLIVER = 22.0
NOTHING = shapely.Polygon()
# Islands of a survey with less than this many square metres can be named by a point in them.
ISLAND = 2_600_000


def surveyed(entries: list[dict]) -> dict[int, tuple[BaseGeometry, BaseGeometry]]:
    """Of each survey, the area it covers, one outline or several, and the land in it."""
    out = {}
    for entry in entries:
        land = [shapely.make_valid(shapely.Polygon([place.spot(p) for p in outline], [[place.spot(p) for p in hole] for hole in holes]))
                for outline, *holes in entry["land"]]
        covered = [place.area(area) for area in entry.get("areas") or [entry["area"]]]
        out[entry["year"]] = (shapely.union_all(covered) if len(covered) > 1 else covered[0], shapely.union_all(land))
    return out


def ages(geography: dict, surveys: dict[int, tuple[BaseGeometry, BaseGeometry]], sea: BaseGeometry, lakes: list) -> Waters:
    """All water until each year of the geography. `sea` is today's bay, ocean, river and canals, `lakes` the rest."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    today = shapely.union_all([sea, *lakes]).intersection(window)
    grown = sea.buffer(SLIVER)

    def drawn(age: dict) -> tuple[int, BaseGeometry]:
        until, bases = place.year(age["until"]), age["surveys"]
        # The first survey that covers a place says what was there, and today's map where none does.
        water, seen, edges = NOTHING, NOTHING, []
        for year in bases:
            area, land = surveys[year]
            water = water.union(area.difference(land).difference(seen))
            seen = seen.union(area)
            edges.append(area.boundary)
        water = _like(water.union(sea.difference(seen)).intersection(window), sea, grown, shapely.union_all(edges).buffer(9))
        for fill in geography["filled"]:
            if place.year(fill["from"]) > until:
                made = _fill(fill, [surveys[year][1] for year in bases], window.difference(sea))
                # A fill with a `shore` goes only as far as the land of that survey.
                water = water.union(made.difference(surveys[fill["shore"]][1]) if "shore" in fill else made)
        for cut in geography["cuts"]:
            if place.year(cut["from"]) > until:
                water = water.difference(place.area(cut["area"]))
        for old in geography["channels"]:
            if place.year(old["from"]) <= until < place.year(old["to"]):
                water = water.union(shapely.LineString([place.spot(p) for p in old["points"]]).buffer(old["width"] / 2))
        # Banks and causeways of earth that ran out into the water and are gone.
        for mole in geography.get("moles", []):
            if place.year(mole["from"]) <= until < place.year(mole["to"]):
                water = water.difference(shapely.LineString([place.spot(p) for p in mole["points"]]).buffer(mole["width"] / 2, cap_style="flat"))
        ponds = [p for p in lakes if _dug(p, geography) <= until]
        return until, without_specks(shapely.union_all([water, *ponds]).intersection(window).buffer(3).buffer(-3))

    # Shapely works outside Python's lock, so that the ages can be drawn at once.
    with ThreadPoolExecutor(4) as pool:
        return Waters(today, list(pool.map(drawn, geography["shores"])))


def _fill(fill: dict, lands: list[BaseGeometry], land: BaseGeometry) -> BaseGeometry:
    """The ground of a fill: the drawn area, or the whole islands at the points given, in the surveys and today."""
    if "area" in fill:
        return place.area(fill["area"])
    spots = shapely.MultiPoint([place.spot(p) for p in fill["islands"]])
    found = [p for shape in (*lands, land) for p in place.polygons(shape) if p.area < ISLAND and p.distance(spots) < 40]
    if not found:
        raise ValueError(f"no island at the points of {fill['name']}")
    return shapely.union_all(found).buffer(12)


def _dug(pond: BaseGeometry, geography: dict) -> int:
    """The year a lake was dug: that of the first drawn area it lies in, or else the time of the quarries after the war."""
    middle = pond.representative_point()
    return next((place.year(d["from"]) for d in geography["dug"] if place.area(d["area"]).contains(middle)), geography["quarried"])


def _like(water: BaseGeometry, sea: BaseGeometry, grown: BaseGeometry, edges: BaseGeometry = NOTHING) -> BaseGeometry:
    """An older water with today's shore wherever the two differ by no more than the surveys' error. `grown`
    is today's water grown by that error. At the edges of the surveys, slivers of nothing between two of them are left out."""
    def wide(shape: BaseGeometry) -> BaseGeometry:
        core = shape.buffer(-SLIVER / 2)
        return shape.intersection(core.buffer(SLIVER / 2 + 4)) if not core.is_empty else core

    more, less = wide(water.difference(sea)), wide(sea.difference(water))
    # A stream or canal of the older water that is narrower than the error is kept where today has land.
    narrow = water.difference(grown).difference(edges)
    return shapely.union_all([sea.difference(less), more, narrow])
