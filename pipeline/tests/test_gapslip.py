import io
import zipfile

import pytest

from atlas.importers.gapslip import read_calibrated, read_dating_methods, read_ods_rows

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


def make_ods(rows):
    """A minimal ODS file whose first sheet holds rows, with repeated cells as LibreOffice writes them."""
    table = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
    text = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"
    body = "".join(
        "<table:table-row>"
        + "".join(f"<table:table-cell><text:p>{value}</text:p></table:table-cell>" for value in row)
        + '<table:table-cell table:number-columns-repeated="1000"/></table:table-row>'
        for row in rows
    )
    content = (
        f'<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        f'xmlns:table="{table}" xmlns:text="{text}"><office:body><office:spreadsheet>'
        f'<table:table table:name="Sheet1">{body}'
        '<table:table-row table:number-rows-repeated="1000"><table:table-cell/></table:table-row>'
        "</table:table></office:spreadsheet></office:body></office:document-content>"
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as ods:
        ods.writestr("content.xml", content)
    return buffer.getvalue()


HEADER = ["Region", "Dating_Method", "LAB_ID", "Latitude"]


def test_reads_ods_rows_and_drops_repeated_empty_cells():
    assert read_ods_rows(make_ods([HEADER, ["Bay", "U-Th", "C-1", "-17.5"]])) == [
        HEADER,
        ["Bay", "U-Th", "C-1", "-17.5"],
    ]


def test_dating_methods_join_on_folder_and_lab_id(tmp_path):
    folder = "sea_level_data/Australia/Cairns"
    path = make_zip(tmp_path / "g.zip", {
        f"{folder}/data.ods": make_ods([
            HEADER,
            ["Cairns", "radiocarbon", "Lu-3605", "-17"],
            ["Cairns", "U-Th", "C-1", "-17"],
            # The same code with two methods is ambiguous and left out.
            ["Cairns", "radiocarbon", "X-1", "-17"],
            ["Cairns", "OSL", "X-1", "-17"],
        ]),
        f"{folder}/calibrated.txt": ROW,
    })
    member = f"{ROOT}/{folder}/calibrated.txt"
    assert read_dating_methods(path) == {(member, "Lu-3605"): "radiocarbon", (member, "C-1"): "U-Th"}
    # The key matches the member read_calibrated reports for each row.
    assert read_calibrated(path)[0].member == member


def test_rows_from_non_commercial_sets_are_withheld(tmp_path):
    from atlas.importers.gapslip import references, withheld

    seamis = ROW.replace("HjortEtal1997", "ScheffersEtal2012,MannEtal2019")
    russia = ROW.replace("HjortEtal1997", "BaranskayaEtal2018a,BaranskayaEtal2018")
    path = make_zip(tmp_path / "g.zip", {"sea_level_data/A/B/calibrated.txt": ROW + seamis + russia})
    rows = read_calibrated(path)
    assert references(rows[1]) == ["ScheffersEtal2012", "MannEtal2019"]
    assert [withheld(r) is None for r in rows] == [True, False, False]
    assert "SEAMIS" in withheld(rows[1])
