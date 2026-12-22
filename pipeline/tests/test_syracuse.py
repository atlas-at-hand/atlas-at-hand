"""Syracuse: the canal that made Ortygia an island again, how its lots fill and empty, the grids of the ancient quarters and the railways."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.syracuse import fabric, modern, quarries
from atlas.derivations.syracuse.harbours import harbours
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.SYRACUSE):
        yield


def box(x: float, y: float, width: float, depth: float) -> list[list[float]]:
    lon, lat = place.to_globe([x, x + width, x + width, x], [y, y, y + depth, y + depth])
    return [[float(a), float(o)] for a, o in zip(lat, lon, strict=True)]


def test_the_canal_is_land_between_the_greek_causeway_and_the_spanish():
    # Two harbours, west and east, with an isthmus of 200 m between them and today's canal in its middle.
    sea = shapely.union_all([shapely.box(-1000, -500, -100, 500), shapely.box(100, -500, 1000, 500)])
    geography = {"fills": [{"name": "Isthmus", "year": "540 BCE", "area": box(-150, -200, 300, 400)}, {"name": "Quay", "year": 1880, "area": box(100, -500, 200, 1000)}],
                 "canal": {"year": 1552, "area": box(-120, -30, 240, 60), "island": box(-20, -10, 40, 20)}}
    shore, middle = harbours(sea, geography), shapely.Point(-60, 0)
    assert shore.years == [-539, 1552, 1880]
    # Water before the causeway, land until the canal was dug, and water since.
    assert shore.before(-539).contains(middle)
    assert not shore.before(1552).contains(middle)
    assert shore.before(1880).contains(middle) and shore.today.contains(middle)
    # The rest of the isthmus was won from the sea in 540 BCE, and the island in the canal is land.
    assert shore.land_since(shapely.Point(-60, 100)) == -539 and not shore.today.contains(shapely.Point(0, 0))


def test_the_canal_of_the_city_goes_through_its_isthmus():
    geography = place.content("geography")
    canal, isthmus = place.area(geography["canal"]["area"]), place.area(geography["fills"][0]["area"])
    assert canal.contains(place.area(geography["canal"]["island"]).centroid)
    assert canal.intersection(isthmus).area > 0.5 * canal.area


@pytest.mark.parametrize(("year", "kinds"), [(-600, {"courtyard"}), (50, {"courtyard", "domus"}), (700, {"byzantine"}), (1300, {"medieval"}), (1750, {"tuscan", "palazzo"}),
                                             (1880, {"neoclassical"}), (1900, {"umbertine"}), (1955, {"flats"}), (1975, {"polykatoikia"})])
def test_houses_look_their_age(year, kinds):
    assert {modern.kind_of(year, np.random.default_rng(i)) for i in range(20)} == kinds


def test_the_sack_and_the_earthquake_end_every_house():
    lot, full = shapely.box(0, 0, 12, 18), np.ones(2101 - modern.FOUNDED)
    houses = list(modern.before(lot, modern.FOUNDED, 1960, full, np.random.default_rng(3)))
    assert houses[0].start == modern.FOUNDED and houses[-1].end == 1960
    for blow in (modern.SACK, modern.QUAKE):
        assert any(h.end == blow for h in houses) and not any(h.start < blow < h.end for h in houses)
    assert list(modern.before(lot, modern.FOUNDED, 1960, full * 0, np.random.default_rng(3))) == []


def test_ortygia_is_nearly_empty_after_the_sack():
    share = modern.share(place.content("geography"))
    lots = [list(modern.before(shapely.box(0, 0, 12, 18), modern.FOUNDED, 1960, share, np.random.default_rng(i))) for i in range(200)]
    standing = {year: sum(any(h.start <= year < h.end for h in lot) for lot in lots) for year in (modern.FOUNDED, -400, 877, 885, 1600)}
    assert 5 < standing[modern.FOUNDED] < 60 < standing[-400]
    assert standing[885] < 0.3 * standing[877] and standing[1600] > 150


def test_no_ancient_house_stands_in_the_streets_of_a_grid():
    area = box(0, 0, 400, 300)
    quarter = {"name": "Achradina", "grid": 5, "levels": [["500 BCE", 1], ["250 BCE", 1]], "area": area}
    houses = fabric.early({"early": [quarter], "streets": [], "gardens": []}, shapely.Polygon())
    streets = fabric.blocks({"turn": 5, "block": fabric.BLOCK, "width": fabric.WIDTH}, place.area(area))
    assert len(houses) > 150
    assert max(h.shape.intersection(streets).area for h in houses) < 1
    assert {h.kind for h in houses} == {"courtyard"}


@pytest.mark.parametrize(("tags", "at", "years"), [
    ({"railway": "rail"}, (15.20, 37.14), modern.COAST), ({"railway": "rail"}, (15.2555, 37.09), modern.TUNNEL),
    ({"railway": "rail", "name": "Ferrovia Xirbi - Gela - Siracusa"}, (15.25, 37.04), modern.NOTO),
    ({"railway": "abandoned"}, (15.299, 37.09), modern.BELT), ({"railway": "razed"}, (15.22, 37.066), modern.NARROW),
    ({"railway": "disused"}, (15.2844, 37.0651), modern.QUAYSIDE), ({"highway": "primary"}, (15.28, 37.08), None)])
def test_every_railway_has_its_years(tags, at, years):
    lon, lat = at
    assert modern.railway(Feature("w1", tags, shapely.LineString([(lon, lat - 0.001), (lon, lat + 0.001)]))) == years


def test_the_quarries_are_those_of_the_map():
    pit = Feature("w1", {"natural": "cliff"}, shapely.Polygon([[lon, lat] for lat, lon in box(0, 0, 100, 50)]))
    assert quarries([pit], {"quarries": ["w1"]}).area == pytest.approx(5000, rel=0.01)
    with pytest.raises(ValueError, match="w2"):
        quarries([pit], {"quarries": ["w1", "w2"]})
