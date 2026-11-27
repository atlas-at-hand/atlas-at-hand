import zipfile

import pytest

from atlas.importers.gapslip import read_calibrated

ROOT = "evangowan-paleo_sea_level-1c72e2f"
ROW = "Lu-3605\t-63.927\t-57.507\t8109\t338\t-1.0\t5.0\t2.0\t2.0\tHjortEtal1997\n"


def make_zip(path, members):
    with zipfile.ZipFile(path, "w") as archive:
        for name, text in members.items():
            archive.writestr(f"{ROOT}/{name}", text)
    return path


def test_reads_every_location_and_skips_blank_lines(tmp_path):
    path = make_zip(tmp_path / "g.zip", {
        "sea_level_data/Antarctica/James_Ross_Island/calibrated.txt": ROW + "\n",
        "sea_level_data/Europe/Baltic/Estonia/calibrated.txt": ROW,
        "sea_level_data/Europe/Baltic/Estonia/data.ods": "not read",
        "calibrated.txt": ROW,
    })
    rows = read_calibrated(path)
    assert [(r.region, r.location) for r in rows] == [
        ("Antarctica", "James_Ross_Island"),
        ("Europe", "Baltic/Estonia"),
    ]
    assert rows[0].values["indicator_type"] == "-1.0"
    assert rows[0].values["references"] == "HjortEtal1997"


def test_rejects_a_row_with_the_wrong_column_count(tmp_path):
    path = make_zip(tmp_path / "g.zip", {"sea_level_data/A/B/calibrated.txt": "x\ty\n"})
    with pytest.raises(ValueError, match="expected 10 columns"):
        read_calibrated(path)
