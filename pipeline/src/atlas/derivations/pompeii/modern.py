"""The houses of the towns under Vesuvius since late antiquity: today's, with the years they were built, and those before them.

Outlines come from OpenStreetMap, and hardly any carry a year. The rest take one from Istat's census of 2011, as in
Naples (naples/modern.py): homes are counted by period for each census section. The census puts everything before 1919 in
one period, so those take a year between the time the town reached their place and 1918. When a town reached a place
follows from its size in a few years, drawn by hand (`towns` in geography.yaml). Where an eruption destroyed much of a
town (`struck`), many houses end in that year and others follow.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
from rasterio.warp import transform

from atlas.derivations.city import built, place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.shores import Shores
from atlas.derivations.city.today import Outline, dice, started
from atlas.derivations.naples.modern import CENSUS, SLOPED, before, looks, outlines, share
from atlas.derivations.rome.modern import Census
from atlas.importers import istat_2011

# How uneven the edge of a town is, in metres.
RAGGED = 40
# How many of the houses that stood in a town that an eruption struck were lost.
LOST = 0.65
# Greenhouses came to the plain of the Sarno from these years on, and small ones far away are left out.
GLASS, SMALLEST = (1970, 2015), 250


@dataclass
class Town:
    name: str
    middle: tuple[float, float]
    years: np.ndarray
    radius: np.ndarray
    struck: list[int]

    def reached(self, x: float, y: float) -> float:
        """When the town had grown to a place, or infinity."""
        away = float(np.hypot(x - self.middle[0], y - self.middle[1]))
        return float(np.interp(away, self.radius, self.years)) if away <= self.radius[-1] else np.inf

    def ground(self, year: int) -> shapely.Geometry:
        """The town of a year as a circle."""
        if year < self.years[0]:
            return shapely.Polygon()
        return shapely.Point(self.middle).buffer(float(np.interp(year, self.years, self.radius)), 12)


def towns(geography: dict) -> list[Town]:
    return [Town(t["name"], place.spot(t["at"]), np.array([y for y, _ in t["radius"]], float), np.array([r for _, r in t["radius"]], float), t.get("struck", []))
            for t in geography["towns"]]


def ground(found: list[Town], year: int) -> shapely.Geometry:
    return shapely.union_all([t.ground(year) for t in found])


def rows(features, taken: set[str], closed: shapely.Geometry) -> list[Outline]:
    """Today's buildings outside the digs, whose ruins ancient.py makes."""
    shapely.prepare(closed)
    return [r for r in outlines(features, taken) if not closed.contains(r.middle)
            and not (r.tags["building"] in ("greenhouse", "roof") and r.shape.area < SMALLEST and max(abs(r.middle.x), abs(r.middle.y)) > 3_000)]


def buildings(found: list[Outline], data_dir: Path, geography: dict, shores: Shores, census: Census) -> list[Building]:
    """Everything that stands today, and what stood on its lots before."""
    x, y = np.array([[r.middle.x, r.middle.y] for r in found]).T
    lon, lat = place.to_globe(x, y)
    east, north = transform("EPSG:4326", istat_2011.CRS, lon, lat)
    counted = census.years(census.find(np.array(east), np.array(north)), [r.name for r in found])
    means = built.heights(data_dir, x, y)
    places, occupied = towns(geography), share(geography)
    out: list[Building] = []
    for row, drawn, mean in zip(found, counted.tolist(), means.tolist(), strict=True):
        tags, shape, middle, own = row.tags, row.shape, row.middle, dice(row.name)
        px, py = own.normal(middle.x, RAGGED), own.normal(middle.y, RAGGED)
        town = min(places, key=lambda t: t.reached(px, py))
        first = town.reached(px, py)
        reached = int(first) if np.isfinite(first) else None
        if known := started(tags, own):
            year = known
        elif tags["building"] == "greenhouse":
            year = int(own.integers(*GLASS))
        elif drawn >= CENSUS:
            year = drawn
        elif reached is None:
            year = int(own.integers(1780, CENSUS))
        else:
            low = max(reached, 1660)
            year = int(own.triangular(low, max(low + 1, 1840), max(low + 2, CENSUS))) if low < CENSUS - 2 else int(own.integers(1900, CENSUS))
        fires = []
        if reached is not None:
            for fire in town.struck:
                if reached >= fire or own.random() > LOST:
                    continue
                fires.append(fire)
                if year < fire and not known:
                    year = fire + int(own.integers(2, 25))
            reached = min(reached, year)
        if (won := shores.land_since(middle)) and year <= won:
            year = won + int(own.integers(1, 10))
        kind, height = looks(tags, shape.area, year, mean=mean, rng=own)
        building = Building(shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)), paved=tags["building"] != "greenhouse")
        out.append(roofed(building, 0.36) if own.random() < SLOPED.get(kind, 0) else building)
        if kind == "hall" or shape.area < 40 or reached is None or reached >= year - 8:
            continue
        out += before(shape, max(reached, won or reached), year, fires, occupied, own)
    return out


# Railways that are not in the map's class `rail`, or are of other years, by part of their name: first and last year.
RAILWAYS = (("Monte del Vesuvio", 2008, place.NOW), ("alta velocit", 2009, place.NOW), ("Raccordo AV", 2009, place.NOW), ("Santa Lucia", 1977, place.NOW), ("Sarno-Salerno", 2008, place.NOW),
            ("Napoli – Salerno", 1844, place.NOW), ("Torre Annunziata – Castellammare", 1842, place.NOW), ("Castellammare di Stabia – Gragnano", 1885, 2010),
            ("Cancello-Torre Annunziata", 1885, 2006), ("Cancello – Torre Annunziata", 1885, 2006), ("Cancello-Avellino", 1861, place.NOW), ("Codola", 1882, place.NOW),
            ("Ottaviano – Sarno", 1891, place.NOW), ("Barra – Poggiomarino", 1904, place.NOW), ("Torre Annunziata – Sorrento", 1934, place.NOW),
            ("Baiano", 1885, place.NOW), ("Botteghelle", 1990, place.NOW), ("Volla", 2001, place.NOW))


def railways(features, water: shapely.Geometry) -> list[dict]:
    """The lines of the state and of the Circumvesuviana, each from the year it opened."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    groups: dict[tuple[int, int], list] = {}
    for f in features:
        if f.tags.get("railway") not in ("rail", "narrow_gauge", "disused", "abandoned") or f.shape.geom_type != "LineString" or f.tags.get("tunnel") or f.tags.get("service"):
            continue
        name = f.tags.get("name", "")
        years = next(((first, last) for part, first, last in RAILWAYS if part in name), (1925, place.NOW) if f.tags["railway"] in ("rail", "narrow_gauge") else None)
        if years:
            groups.setdefault(years, []).append(place.plane(f.shape).intersection(window).difference(water))
    out = []
    for (first, last), pieces in sorted(groups.items()):
        for piece in shapely.get_parts(shapely.line_merge(shapely.union_all(pieces))):
            if piece.geom_type == "LineString" and piece.length > 25:
                out.append({"from": first, "to": last, "width": 5.0, "surface": "rail", "points": np.round(np.array(piece.simplify(1.2).coords), 1).tolist()})
    return out


def roads(features) -> list:
    """The features without the railways, which `railways` draws."""
    return [f for f in features if not f.tags.get("railway")]
