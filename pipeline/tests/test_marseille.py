"""Marseille: IGN's buildings and their years, the harbour that silted up and the basins that were dug and filled, the houses
of each age, and that the hand-written content holds together."""

import json

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.quarters import Quarter
from atlas.derivations.city.shores import Waters
from atlas.derivations.marseille import fabric, modern
from atlas.derivations.marseille.waters import dry_since, waters
from atlas.importers import bd_topo_marseille
from atlas.importers.bd_topo_marseille import Record


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.MARSEILLE):
        yield


def corners(*box):
    """A box in metres as the content writes it, latitude before longitude."""
    return [[lat, lon] for lon, lat in (place.to_globe(x, y) for x, y in shapely.box(*box).exterior.coords[:-1])]


def district(name, old=False):
    return fabric.District(Quarter(name, shapely.box(0, 0, 100, 100), np.array([0, 1]), np.array([0.0, 1.0]), 400), None, old)


def row(year=None, height=12.0, floors=4, nature="Indifférenciée", use="Résidentiel", area=300.0):
    side = area**0.5
    return modern.Outline(Record("BATIMENT1", shapely.Point(5.376, 43.295), year, height, floors, nature, use), shapely.box(0, 0, side, side), shapely.Point(side / 2, side / 2))


def test_a_building_is_read_with_its_year_height_and_floors(tmp_path):
    file = tmp_path / "page.json"
    file.write_text(json.dumps({"features": [{
        "geometry": {"type": "MultiPolygon", "coordinates": [[[[893000, 6247000, 9], [893010, 6247000, 9], [893010, 6247010, 9], [893000, 6247000, 9]]]]},
        "properties": {"cleabs": "BATIMENT1", "nature": "Indifférenciée", "usage_1": None, "date_d_apparition": "1952-01-01Z", "nombre_d_etages": 7, "hauteur": 21.5}}]}))
    found, = bd_topo_marseille.read(file)
    assert (found.id, found.year, found.height, found.floors, found.use) == ("BATIMENT1", 1952, 21.5, 7, "")
    assert found.shape.centroid.x == pytest.approx(5.378, abs=0.02)
    assert found.shape.centroid.y == pytest.approx(43.294, abs=0.02)


def test_the_harbour_gives_way_to_land_and_a_dock_comes_and_goes():
    sea = shapely.box(-5000, -100, 0, 100)
    geography = {"fills": [{"year": 200, "area": corners(0, -100, 100, 100)}, {"since": 1690, "year": 1927, "area": corners(200, -50, 300, 50)}],
                 "dug": [{"until": 1829, "area": corners(-300, -40, -200, 40)}]}
    ages = waters(sea, geography)
    silted, dock, careening = shapely.Point(50, 0), shapely.Point(250, 0), shapely.Point(-250, 0)
    assert ages.before(100).contains(silted) and not ages.before(300).contains(silted)
    assert [ages.before(year).contains(dock) for year in (1600, 1800)] == [False, True]
    assert not ages.today.contains(dock)
    assert not ages.before(1800).contains(careening) and ages.before(1900).contains(careening)
    assert dry_since(ages, silted) == 200
    assert dry_since(ages, dock) == 1927
    assert dry_since(ages, shapely.Point(400, 0)) is None


def test_no_house_of_today_is_older_than_the_ground_it_stands_on():
    # The tax office says 1800, but the quarter was blown up in 1943.
    zone = modern.Zone("Rebuilt by the Vieux-Port", (1948, 1957), shapely.box(-10, -10, 50, 50), never_before=1943)
    found, = modern.buildings([row(1800)], None, [zone], fabric.Reached([]), [], Waters(shapely.box(900, 0, 901, 1), []))
    assert 1948 <= found.start <= 1957


@pytest.fixture(autouse=True)
def satellites(monkeypatch):
    monkeypatch.setattr(modern.built, "shares", lambda data_dir, x, y: None)
    monkeypatch.setattr(modern.built, "years", lambda shares, throw: np.full(len(throw), 1975))


def test_a_round_year_is_spread_and_an_exact_one_is_kept():
    rng = np.random.default_rng(0)
    spread = {modern.year(row(1900), None, 0, fabric.Reached([]), rng) for _ in range(200)}
    assert min(spread) >= 1878 and max(spread) <= 1914 and len(spread) > 20
    assert modern.year(row(1967), None, 0, fabric.Reached([]), rng) == 1967


@pytest.mark.parametrize(("year", "changes", "kind"), [
    (1620, {}, "tuscan"), (1780, {}, "milanese"), (1935, {}, "gemeindebau"), (1970, {"height": 40.0}, "panel"), (2015, {"height": 140.0}, "glass"),
    (1870, {"nature": "Eglise"}, "church"), (1980, {"use": "Industriel"}, "hall")])
def test_todays_houses_look_their_age(year, changes, kind):
    assert modern.looks(row(**changes), year, modern.Zone("Le Panier", (1580, 1800), None), np.random.default_rng(0)).kind == kind


@pytest.mark.parametrize(("name", "start", "kinds"), [
    ("Saint-Laurent", -590, {"danish_thatched", "house"}), ("The hill of the Moulins", -300, {"house", "domus"}), ("The hill of the Carmes", 800, {"medieval", "danish_thatched"})])
def test_houses_before_the_medieval_streets_look_their_age(name, start, kinds):
    rng = np.random.default_rng(1)
    quarter = Quarter(name, shapely.box(0, 0, 100, 100), np.array([0, 1]), np.array([0.0, 1.0]), 400)
    assert {fabric._early(quarter, shapely.box(0, 0, 20, 24), start, start + 90, rng).kind for _ in range(120)} == kinds


def test_the_blown_up_quarter_is_low_heaps_and_other_ruins_keep_their_walls():
    lost, shell = (fabric.Building(shapely.box(0, 0, 9, 14), "ruin", 3.0, year, year + 5) for year in (1943, 1944))
    found = fabric.heaps([lost, shell])
    assert shell in found and lost not in found
    assert all(b.height < 3 and (b.start, b.end) == (1943, 1948) for b in found if b is not shell)


def test_houses_of_the_enlarged_city_are_taller_than_those_of_a_suburb():
    rng = np.random.default_rng(3)
    inside = [fabric._house(shapely.box(0, 0, 9, 14), 1700, 1900, district("Belsunce"), rng).height for _ in range(50)]
    outside = [fabric._house(shapely.box(0, 0, 9, 14), 1700, 1900, district("Endoume and Bompard"), rng).height for _ in range(50)]
    assert min(inside) >= 11 > max(outside)


def test_every_quarter_named_in_the_code_is_in_the_content():
    geography = place.content("geography")
    assert {d["name"] for d in geography["districts"]} >= {*fabric.TALL}
    assert {e["name"] for e in geography["early"]} >= {*fabric.COURTS}


def test_the_old_places_are_empty_of_new_houses_at_their_end():
    for entry in place.content("geography")["early"]:
        assert entry["levels"][-1][1] == 0, entry["name"]
