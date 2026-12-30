"""The motorways of Miami with the years they opened.

The years are those in which each road inside the city's square opened, from the articles on them, and can be a few
years off for a single stretch. The ground they took, Overtown's most of all, is cleared by the same code as in Los
Angeles (derivations/los_angeles/roads.py).
"""

from __future__ import annotations

import shapely

from atlas.derivations.city.shores import Waters


def year(tags: dict[str, str], at: shapely.Point) -> int | None:
    """The year a carriageway opened, by its number. None for the lanes on top of or beside another motorway."""
    name = tags.get("name", "")
    if "Express" in name and "Lane" in name:
        return None
    refs = set(tags.get("ref", "").replace(" ", "").replace("FL", "SR").split(";"))
    if "I95" in refs:
        # From the north to 36th Street in 1961, through Overtown to its end south of the river by 1968.
        return 1961 if at.y > 3300 else 1968
    if "I395" in refs or "MacArthur" in name:
        return 1971 if at.x < 1100 else 1920
    if "I195" in refs or "SR112" in refs or "Tuttle" in name or "Airport Expressway" in name:
        return 1961
    if "SR836" in refs or "Dolphin" in name:
        return 1969
    if "SR826" in refs or "Palmetto" in name:
        return 1961
    if "SR924" in refs or "Gratigny" in name:
        return 1992
    return 1969


def on_land(streets: list[dict], ages: Waters, first: int = 1896) -> list[dict]:
    """The streets, with each piece on made ground from the year after that ground was land, for ground made after the year
    `first`. What crosses today's water is a bridge."""
    shore = ages.today.buffer(4)
    made = [(until, shapely.STRtree(shapely.get_parts(shape.difference(shore).buffer(-1).buffer(1)))) for until, shape in ages.ages if until > first]
    out = []
    for road in streets:
        # What is left of the road, taken apart from the newest ground to the oldest.
        rest = shapely.LineString(road["points"])
        for until, grounds in reversed(made):
            if until < road["from"]:
                break
            near = grounds.query(rest, predicate="intersects")
            if not len(near):
                continue
            ground = shapely.union_all(grounds.geometries[near])
            out += [_piece(road, line, until + 1) for line in _lines(rest.intersection(ground))]
            rest = rest.difference(ground)
        out += [_piece(road, line, road["from"]) for line in _lines(rest)]
    return out


def _lines(shape: shapely.Geometry) -> list[shapely.LineString]:
    merged = shapely.line_merge(shape) if shape.geom_type == "MultiLineString" else shape
    return [line for line in shapely.get_parts(merged) if line.geom_type == "LineString" and line.length > 6]


def _piece(road: dict, line: shapely.LineString, since: int) -> dict:
    return {**road, "from": max(road["from"], since), "points": [list(p) for p in line.coords]}
