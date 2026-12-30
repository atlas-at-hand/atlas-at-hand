"""What Volubilis has that other cities do not: towns of five ages on one hill, heaps, wall feet that come back with the digs, and a holy town that still stands."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import landmarks, place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.volubilis import AGES, LATER, OLD_YEARS, _closed, fabric, modern, trees


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.VOLUBILIS):
        yield


@pytest.fixture(scope="module")
def houses() -> list[Building]:
    with place.visit(place.VOLUBILIS):
        geography = place.content("geography")
        return fabric.towns(geography, [], _closed(geography))


def _area(*names: str) -> shapely.Geometry:
    return shapely.union_all([place.area(t["area"]) for t in place.content("geography")["towns"] if t["name"] in names])


def _stand(houses: list[Building], year: int, area: shapely.Geometry) -> list[Building]:
    shapely.prepare(area)
    return [b for b in houses if b.start <= year < b.end and b.kind != "ruin" and area.contains(b.shape.centroid)]


def test_the_towns_come_and_go_on_the_hill(houses):
    hill = shapely.Point(-700, 350).buffer(700)
    many = {year: len(_stand(houses, year, hill)) for year in (-250, 217, 450, 800, 1200, 1900)}
    assert many[217] > 2 * many[-250] > 100
    assert many[800] > 150
    assert many[450] < 60 and many[1200] < 10 and many[1900] == 0


def test_moulay_idriss_stands_close_today(houses):
    tasga = _area("Tasga")
    now = _stand(houses, 2024, tasga)
    assert all(b.end == place.NOW for b in now)
    assert sum(b.shape.area for b in now) > 0.75 * tasga.area
    assert max(b.start for b in houses) <= fabric.THIS_YEAR


def test_the_quarter_by_the_west_gate_is_empty_between_the_garrison_and_the_craftsmen(houses):
    quarter = _area("Quarter outside the west gate")
    before, between, after = (len(_stand(houses, year, quarter)) for year in (735, 775, 830))
    assert between < 0.25 * min(before, after)


def test_a_heap_ends_when_a_new_house_stands():
    old = [Building(shapely.box(i * 20, 0, i * 20 + 12, 12), "domus", 5, 200, 400, seed=i) for i in range(60)]
    new = [Building(b.shape, "mudbrick", 3, 500, 800, seed=900) for b in old]
    free, taken = fabric.heaps(old), fabric.heaps([*old, *new])
    assert len(free) > 20 and max(h.end for h in free) > 700
    assert all(h.end <= 500 for h in taken if h.start == 400)
    assert all(h.height < 1.5 and not h.paved for h in free)


def test_wall_feet_come_back_only_from_the_year_of_the_dig():
    geography = place.content("geography")
    dug = {t["name"]: place.year(t["dug"]) for t in geography["towns"] if "dug" in t}
    assert dug and min(dug.values()) >= 1915
    feet = fabric.laid_open(geography, shapely.Polygon())
    assert len(feet) > 200
    assert min(b.start for b in feet) >= min(dug.values())
    assert all(b.end == place.NOW and b.height < 2 and b.shape.interiors for b in feet)


def test_a_ragged_block_becomes_houses_and_a_hall_stays():
    rng = np.random.default_rng(1)
    row = lambda shape, **tags: today.Outline("w1", {"building": "yes", **tags}, shape, shape.centroid)  # noqa: E731
    cross = shapely.union_all([shapely.box(-40, -6, 40, 6), shapely.box(-6, -40, 6, 40)])
    assert len(modern.split(row(cross), rng)) > 8
    assert len(modern.split(row(cross, name="Hospital"), rng)) == 1
    assert len(modern.split(row(shapely.box(0, 0, 60, 30)), rng)) == 1


def test_the_streets_of_each_age_are_kept_free():
    closed = _closed(place.content("geography"))
    assert set(closed) == set(AGES) == {t["age"] for t in place.content("geography")["towns"]}
    quarter = _area("North-east quarter")
    assert closed["roman"].intersection(quarter).area > 4 * closed["walila"].intersection(quarter).area


def test_only_pieces_of_the_arcades_go_without_a_name():
    entries = place.content("landmarks")
    minor = [e for e in entries if e.get("minor")]
    assert minor and all(e["shape"]["form"] == "arcade" for e in minor)
    assert any(e["shape"].get("form") == "arcade" for e in entries if not e.get("minor"))


def test_no_named_house_of_the_quarter_stands_in_another():
    prints = []
    for e in place.content("landmarks"):
        if "House of" in e["name"] or "Palace of" in e["name"]:
            x, y = place.spot(e["at"])
            prints.append((e["name"], landmarks.footprint(landmarks.placed(e["shape"], x, y, None, e["id"]), "whole", x, y, e["turn"], None)))
    assert len(prints) > 20
    for i, (name, a) in enumerate(prints):
        for other, b in prints[i + 1:]:
            assert a.intersection(b).area < 0.12 * min(a.area, b.area), (name, other)


def test_bushes_line_the_dry_bed_of_the_fertassa():
    bed = place.line(place.content("geography")["river"]["brook"])
    planted = trees.Planting(shapely.Polygon(), [], seed=1)
    trees.brook(planted, bed)
    assert len(planted.all()) > bed.length / 20


def test_the_paving_reaches_today_and_the_shape_is_known():
    first, step = OLD_YEARS
    assert first < place.VOLUBILIS.first and first + 254 * step > fabric.THIS_YEAR > LATER
    assert "volubilitan" in landmarks.KINDS
