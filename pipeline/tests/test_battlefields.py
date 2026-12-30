"""The ground of the battles, as the map reads it."""

import numpy as np

from atlas.derivations import battlefields, happenings
from atlas.importers.battlefields import COMMITS

BATTLE = {
    "start": "1815-06-17T20:00", "view": {"center": [4.41, 50.68], "size_km": [6, 4]},
    "terrain": {
        "ground": {"default": {"kind": "stubble"}, "areas": [{"kind": "woods", "name": "The wood", "polygon": [[4.41, 50.68], [4.42, 50.68], [4.42, 50.69]], "until": "1815-06-18T12:00"}]},
        "features": [
            {"kind": "road", "name": "The road", "width_m": 9, "line": [[4.40, 50.68], [4.41, 50.68], [4.41, 50.69]]},
            {"kind": "earthwork", "line": [[4.40, 50.68], [4.41, 50.68], [4.41, 50.69]], "from": "1815-06-18T10:00"},
            {"kind": "windmill", "at": [4.41, 50.68]},
        ],
    },
}
RELIEF = {"bbox": [4.38, 50.66, 4.44, 50.70], "interval": 5, "resolution_m": 30, "contours": [{"elev": 100, "lines": [[[4.40, 50.68], [4.405, 50.68], [4.41, 50.68]]]}], "source": "made up"}


def test_the_ground_comes_out_in_metres_and_minutes():
    out = battlefields.field(BATTLE, RELIEF)
    assert out["ground"] == "stubble" and out["areas"][0]["label"] == "The wood"
    assert out["areas"][0]["until"] == 36 * 60
    road, works, mill = out["features"]
    # The road bends and the earthwork keeps its corner. Both begin 0.01 degrees west of the middle.
    assert len(road["lines"][0]) > len(works["lines"][0]) == 6
    assert road["lines"][0][:2] == works["lines"][0][:2] == [-705.4, 0]
    assert road["width"] == 9 and mill["at"] == [0, 0]
    assert works["from"] == 34 * 60 and "from" not in road
    assert out["contours"] == [{"height": 100, "lines": [[-705, 0, 0, 0]]}]


def test_smoothing_keeps_the_ends():
    line = np.array([[0, 0], [100, 0], [100, 100]], float)
    out = battlefields.smooth(line)
    assert out[0].tolist() == [0, 0] and out[-1].tolist() == [100, 100] and np.hypot(*(out - [100, 0]).T).min() > 10


def test_every_battlefield_has_its_battle():
    assert set(COMMITS) <= {one.id for one in happenings.everything()[0]}
