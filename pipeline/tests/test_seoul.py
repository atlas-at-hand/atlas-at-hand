"""What Seoul has that no other city has: walls that stand in part, the Han's islands and old beds, and the years of towers."""

import numpy as np
import pytest
import shapely

from atlas.derivations import seoul
from atlas.derivations.city import place
from atlas.derivations.seoul import modern, waters
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.SEOUL):
        yield


@pytest.fixture
def geography():
    return place.content("geography")


def _lonlat(points):
    return shapely.LineString([(lon, lat) for lat, lon in points])


def test_a_wall_keeps_what_stands_and_ends_the_rest_where_it_was_torn_down():
    lat, lon = place.SEOUL.lat, place.SEOUL.lon
    ring = [[lat, lon], [lat, lon + 0.02], [lat, lon + 0.04], [lat, lon + 0.06]]
    stands = Feature("w1", {"barrier": "city_wall", "name": "Wall"}, _lonlat(ring[:2]))
    # A piece without a name on the ring stands too, and one away from it does not.
    nameless = Feature("w2", {"barrier": "city_wall"}, _lonlat([ring[2], ring[3]]))
    apart = Feature("w3", {"barrier": "city_wall"}, _lonlat([[lat + 0.01, lon], [lat + 0.01, lon + 0.02]]))
    geography = {"walls": [
        {"name": "Ring", "standing": ["Wall"], "ring": ring, "lost": [[lat, lon + 0.03, 1915]], "lost_to": 1960, "from": 1396},
        {"name": "Other", "points": ring[:2], "from": 1500},
    ]}
    seoul._walls(geography, [stands, nameless, apart])
    walls = geography["walls"]
    assert [w["name"] for w in walls].count("Other") == 1
    ring_walls = [w for w in walls if w["name"] == "Ring"]
    standing = next(w for w in ring_walls if "to" not in w)
    lost = next(w for w in ring_walls if "to" in w)
    assert sum(line.length for line in standing["lines"]) == pytest.approx(2 * 1760, rel=0.02)
    # The piece torn down fills the whole gap between the two that stand, and its middle is nearest the
    # gate lost in 1915.
    assert lost["to"] == 1915 and lost["lines"][0].length == pytest.approx(1760, rel=0.02)
    assert all("lost_to" not in w and "standing" not in w for w in walls)


def test_the_islands_and_old_beds_of_the_han_come_and_go_in_their_years(geography):
    entries = [e for e in geography["waters"]["entries"] if "osm" not in e]
    found = waters.waters([], {"waters": {"entries": entries, "others": 1960}}, [])

    def wet(name: str, year: int) -> bool:
        entry = next(e for e in entries if e["name"] == name)
        middle = (place.area(entry["area"]) if "area" in entry else place.line([p[:2] for p in entry["channel"]])).representative_point()
        return found.before(year).contains(middle)

    assert wet("Old bed of the Han at Apgujeong", 1960) and not wet("Old bed of the Han at Apgujeong", 1980)
    assert not wet("Where Bamseom was", 1960) and wet("Where Bamseom was", 1975) and not found.today.contains(
        place.area(next(e for e in entries if e["name"] == "Where Bamseom was")["area"]).representative_point())
    assert wet("Songpa River", 1900) and wet("Songpa River", 1950) and not wet("Songpa River", 1980)


def test_towers_and_blocks_of_flats_are_not_older_than_their_kind():
    rng = np.random.default_rng(1)
    assert min(modern._not_before("glass", 120, rng) for _ in range(200)) >= 1995
    assert min(modern._not_before("slab", 60, rng) for _ in range(200)) >= 1978
    assert min(modern._not_before("panel", 20, rng) for _ in range(200)) >= 1971
    assert modern._not_before("hanok", 5, rng) == 0
