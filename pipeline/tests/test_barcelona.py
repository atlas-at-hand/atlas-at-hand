"""Barcelona: the years of today's houses from the city's counts, the houses of each age, the looks of today's, and the sea and the river of each age."""

import json

import numpy as np
import pytest
import shapely
from rasterio.warp import transform

from atlas.derivations.barcelona import fabric, modern, waters
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.importers import ign_mdt_barcelona, open_data_bcn


@pytest.fixture(autouse=True)
def barcelona():
    with place.visit(place.BARCELONA):
        yield


def test_the_ground_covers_the_city():
    lon, lat = place.to_globe(np.array([-place.HALF, place.HALF]), np.array([-place.HALF, place.HALF]))
    east, north = transform("EPSG:4326", ign_mdt_barcelona.CRS, list(lon), list(lat))
    side = ign_mdt_barcelona.SIDE * ign_mdt_barcelona.COUNT
    assert ign_mdt_barcelona.WEST <= min(east) and max(east) <= ign_mdt_barcelona.WEST + side
    assert ign_mdt_barcelona.SOUTH <= min(north) and max(north) <= ign_mdt_barcelona.SOUTH + side


def test_the_counts_go_to_their_sections(tmp_path):
    counts, sections = tmp_path / "counts.csv", tmp_path / "sections.json"
    counts.write_text("\ufeffCodi_districte,Seccio_censal,Any_construccio,Nombre\n1,1,<1901,7\n1,1,2021-2030,2\n1,2,1961-1970,5\n")
    sections.write_text(json.dumps([{"codi_districte": "01", "codi_seccio_censal": f"00{i}", "geometria_wgs84": f"POLYGON (({i} 0, {i} 1, {i + 1} 1, {i} 0))"} for i in (1, 2)]))
    first, second = open_data_bcn.read(counts, sections)
    assert first.counts[0] == 7 and first.counts[-1] == 2 and sum(first.counts) == 9
    assert second.counts[open_data_bcn.PERIODS.index("1961-1970")] == 5 and second.shape.bounds[0] == 2


class Reached:
    """Stands in for the drawn growth of the city: it had come here by the given year."""

    def __init__(self, year):
        self.at = year

    def year(self, _at, _rng=None):
        return self.at


def test_the_houses_of_a_section_share_out_over_the_decades_as_the_city_counted_them():
    def section(*box):
        lon, lat = place.to_globe(*np.array(shapely.box(*box).exterior.coords).T)
        return shapely.Polygon(np.column_stack([lon, lat]))

    counts = [0] * len(open_data_bcn.PERIODS)
    counts[0], counts[1], counts[4], counts[10] = 40, 20, 30, 10
    empty = [0] * len(counts)
    sections = [open_data_bcn.Section(section(0, 0, 100, 100), counts), open_data_bcn.Section(section(200, 0, 300, 100), empty)]
    rng = np.random.default_rng(1)
    spots = [shapely.Point(*at) for at in rng.uniform(1, 99, (200, 2))] + [shapely.Point(250, 50), shapely.Point(900, 900)]
    floors = [10 if i % 4 == 0 else 5 for i in range(202)]
    years = modern.by_section(sections, spots, floors, Reached(1860))
    # Nobody counted a house in the empty section, and none outside all of them.
    assert set(years) == set(range(200))
    found = np.array([years[i] for i in range(200)])
    assert [np.count_nonzero((found >= a) & (found <= b)) for a, b in ((1860, 1900), (1901, 1940), (1961, 1970), (2021, 2026))] == [80, 40, 60, 20]
    assert found[::4].mean() > np.delete(found, np.s_[::4]).mean() + 10


def test_a_house_the_first_satellites_saw_is_often_older_where_the_city_came_early():
    def ages(year, floors, reached):
        return np.array([modern.aged(year, floors, reached, np.random.default_rng(i)) for i in range(300)])

    assert (ages(1990, 4, 1500) == 1990).all() and (ages(1970, 4, None) == 1970).all()
    old, high = ages(1970, 4, 1500), ages(1970, 12, 1500)
    assert 0.8 < (old < 1970).mean() < 1 and (high < 1970).mean() < 0.4 and old.min() >= 1700


def test_most_houses_the_eixample_lost_had_flat_roofs():
    houses = [Building(shapely.box(0, 0, 15, 20), "umbertine", height, start, 1965, rise=2.0) for start, height in [(1880, 18.0)] * 100 + [(1750, 18.0)] * 10 + [(1880, 7.0)] * 10]
    done = modern.terraced(houses)
    assert 70 < sum(b.rise == 0 for b in done[:100]) < 98 and all(b.rise == 2.0 for b in done[100:])


@pytest.mark.parametrize(("style", "start", "kinds"), [
    ("hut", -500, {"hut"}), ("roman", 100, {"domus", "insula", "house"}), ("roman", 800, {"house"}), ("raval", 1200, {"medieval"}), ("roman", 1400, {"medieval", "house"}),
    ("roman", 1760, {"tuscan", "biedermeier"}), ("raval", 1845, {"tuscan", "biedermeier", "umbertine"}), ("barri", 1760, {"tuscan", "biedermeier"}), ("shanty", 1940, {"whitewashed", "adobe", "dusty"})])
def test_each_age_builds_its_own_houses(style, start, kinds):
    rng = np.random.default_rng(3)
    made = [fabric.house(style, shapely.box(0, 0, 14, 18), start, start + 40, rng) for _ in range(40)]
    assert {b.kind for b in made} <= kinds and len({b.kind for b in made}) >= min(2, len(kinds))
    assert all(b.height < (3.3 if style in ("hut", "shanty") else 21) for b in made)


@pytest.mark.parametrize(("start", "floors", "use", "kinds"), [
    (1780, 5, "yes", {"tuscan", "biedermeier"}), (1895, 6, "yes", {"umbertine", "khedival", "tuscan", "biedermeier"}), (1965, 9, "yes", {"flats", "polykatoikia", "redbrick", "slab"}),
    (1930, 2, "house", {"villa"}), (2010, 1, "industrial", {"hall"}), (1880, 3, "industrial", {"brick"})])
def test_todays_houses_look_their_age(start, floors, use, kinds):
    rng = np.random.default_rng(3)
    made = [modern.look(modern.House("h", shapely.box(0, 0, 30, 20), start, floors, "", {"building": use}, []), rng) for _ in range(30)]
    assert {kind for kind, _, _ in made} <= kinds
    assert all(3 <= height < 9 * floors for _, height, _ in made)


def test_a_dug_basin_was_land_and_the_old_mouth_was_water():
    sea = shapely.box(0, -3000, 3000, 0)

    def ring(*box):
        lon, lat = place.to_globe(*np.array(shapely.box(*box).exterior.coords[:-1]).T)
        return np.column_stack([lat, lon]).tolist()

    geography = {"fills": [{"year": 1880, "area": ring(1000, 0, 2000, 400)}], "lagoon": [{"until": 1000, "area": ring(-900, 100, -300, 500)}],
                 "old_mouth": {"until": 2004, "area": ring(-900, -900, -500, -300)}, "dug": [{"until": 1966, "area": ring(100, -600, 700, -100)}]}
    water = waters.waters(sea, geography)
    assert water.years == [1000, 1880, 1966, 2004]
    spot = shapely.Point
    assert not water.before(1880).contains(spot(400, -300)) and water.before(2004).contains(spot(400, -300))
    assert water.before(1880).contains(spot(1500, 200)) and not water.before(1966).contains(spot(1500, 200))
    assert water.before(2004).contains(spot(-700, -600)) and not water.today.contains(spot(-700, -600))
    assert water.before(1000).contains(spot(-600, 300)) and not water.before(1880).contains(spot(-600, 300))

