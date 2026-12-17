import zipfile

from atlas.importers.gapslip import CALIBRATED_COLUMNS, CalibratedRow
from atlas.importers.hibbert2018 import COLUMNS, Marker, _column, read_markers, read_sheet

MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
RELS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PACKAGE = "http://schemas.openxmlformats.org/package/2006/relationships"


def make_xlsx(path, rows):
    """A workbook with one sheet "Database", its strings shared and its numbers inline, as Excel writes them."""
    strings = []
    body = []
    for r, row in enumerate(rows, start=1):
        cells = []
        for c, value in row.items():
            ref = f"{c}{r}"
            if isinstance(value, str):
                strings.append(value)
                cells.append(f'<c r="{ref}" t="s"><v>{len(strings) - 1}</v></c>')
            else:
                cells.append(f'<c r="{ref}"><v>{value}</v></c>')
        body.append(f'<row r="{r}">{"".join(cells)}</row>')
    with zipfile.ZipFile(path, "w") as book:
        book.writestr("xl/workbook.xml", f'<workbook xmlns="{MAIN}" xmlns:r="{RELS}"><sheets>'
                      '<sheet name="Database" sheetId="1" r:id="rId2"/></sheets></workbook>')
        book.writestr("xl/_rels/workbook.xml.rels", f'<Relationships xmlns="{PACKAGE}">'
                      '<Relationship Id="rId2" Target="worksheets/sheet1.xml"/></Relationships>')
        book.writestr("xl/sharedStrings.xml", f'<sst xmlns="{MAIN}">'
                      + "".join(f"<si><t>{s}</t></si>" for s in strings) + "</sst>")
        book.writestr("xl/worksheets/sheet1.xml", f'<worksheet xmlns="{MAIN}"><sheetData>{"".join(body)}</sheetData></worksheet>')
    return path


def row(**values):
    return {COLUMNS[name]: value for name, value in values.items()}


def test_columns_count_from_a():
    assert [_column("A1"), _column("Z9"), _column("AA2"), _column("HN3")] == [0, 25, 26, 221]


def test_reads_markers_with_bounds_limits_and_rejects(tmp_path):
    header = {"A": "ID", "B": "Source", "C": "Analysis ID"}
    coral = row(id=1, source="Abdul et al., 2016. ", analysis_id="RGF 7-10-3", location="Barbados", latitude=13.04,
                longitude=-59.54, position_estimated="no", dating_method="U/Th", age_ka=9.02, age_uncertainty_ka=0.025,
                sampled_age_ka=9.0221, prsl=-25.5, prsl_low=-27.2, prsl_high=-17.9, limit_upper="n/a",
                limit_lower="n/a", reject_age="no", reject_prsl="no")
    limit = row(id=2, source="X", analysis_id="Wk-1", location="Australia", latitude=-19.0, longitude=147.0,
                position_estimated="Yes", dating_method="14C", age_ka=8.4, age_uncertainty_ka=0.2,
                sampled_age_ka="n/a", prsl="n/a", limit_lower=-24.3, reject_age="no", reject_prsl="yes?")
    path = make_xlsx(tmp_path / "h.xlsx", [header, coral, {}, limit])
    assert read_sheet(path, "Database")[0] == ["ID", "Source", "Analysis ID"]
    first, second = read_markers(path)
    assert (first.source, first.age_ka, first.prsl_low, first.prsl_high, first.rejected) == (
        "Abdul et al., 2016", 9.0221, -27.2, -17.9, False)
    # Without a sampled age the recalculated one counts.
    assert (second.age_ka, second.prsl, second.limit_lower, second.position_estimated, second.rejected) == (
        8.4, None, -24.3, True, True)


def marker(**changes):
    base = dict(id="7", source="S", analysis_id="ANU-2473", radiocarbon_code="ANU-2473", location="Australia",
                site="Townsville", lat=-19.0, lon=147.0, position_estimated=False, dating_method="14C", age_ka=7.0,
                age_uncertainty_ka=0.1, prsl=1.0, prsl_low=0.0, prsl_high=3.0, limit_upper=None, limit_lower=None,
                rejected=False)
    return Marker(**(base | changes))


def test_markers_become_index_or_one_sided_records():
    from atlas.derivations.hibbert import record_of

    index = record_of(marker(), "hibbert-2018")
    assert (index.kind, index.rsl, index.rsl_upper, index.rsl_lower, index.age_bp) == ("index", 1.0, 2.0, 1.0, 7000)
    above = record_of(marker(prsl=None, limit_lower=-24.3), "hibbert-2018")
    assert (above.kind, above.rsl, above.rsl_upper, above.rsl_lower) == ("marine_limiting", -24.3, 0.0, 0.0)
    below = record_of(marker(prsl=None, limit_upper=2.0), "hibbert-2018")
    assert below.kind == "terrestrial_limiting"
    assert record_of(marker(prsl=None), "hibbert-2018") is None
    assert record_of(marker(dating_method="OSL"), "hibbert-2018").properties["epoch_assumed"] is True


def gapslip_row(sample_code, lat, lon, age, rsl):
    values = dict.fromkeys(CALIBRATED_COLUMNS, "")
    values |= {"sample_code": sample_code, "latitude": str(lat), "longitude": str(lon), "median_age": str(age),
               "rsl": str(rsl)}
    return CalibratedRow("Australia", "Townsville", "x/calibrated.txt", values)


def test_markers_gapslip_holds_are_found_by_code_or_by_place_age_and_height():
    from atlas.derivations.hibbert import duplicates, record_of

    def entry(m):
        return m.id, (m, record_of(m, "h"))

    records = dict([
        entry(marker(id="same code")),
        entry(marker(id="same place", analysis_id="not reported", radiocarbon_code="")),
        entry(marker(id="other", analysis_id="not reported", radiocarbon_code="", age_ka=3.0)),
        entry(marker(id="bare number", analysis_id="410", radiocarbon_code="", age_ka=3.0)),
    ])
    rows = [
        gapslip_row("ANU2473_1", -20.0, 147.5, 9000, -5.0),  # same code under GAPSLIP's suffix, 120 km away
        gapslip_row("YAUT-1", -19.05, 147.0, 7050, 1.4),  # 6 km away, 50 years and 0.4 m apart
        gapslip_row("410", -19.0, 147.0, 12000, -40.0),  # a bare number matches nothing
    ]
    assert duplicates(records, rows) == {"same code", "same place"}
