"""Hibbert et al. (2018), sea-level markers from the Last Glacial Maximum to the present.

One spreadsheet on Figshare. Its sheet "Database" has a row per dated sample,
under a header row. read_sheet reads any sheet as delivered, with the values
left as strings. Quirks are in .claude/skills/source-import/SKILL.md.
"""

from __future__ import annotations

import re
import zipfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from atlas.fetch import Download

SOURCE_ID = "hibbert-2018"
FILE = "Database_PUBLIC_FINAL.xlsx"

DOWNLOADS = [Download(FILE, "https://ndownloader.figshare.com/files/10498975", "0e5a8cb311fd164850e24054713063b0")]

DATABASE = "Database"

_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_RELS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PACKAGE = "http://schemas.openxmlformats.org/package/2006/relationships"


def _column(reference: str) -> int:
    """0 for column A, from a cell reference such as AB12."""
    letters = re.match(r"[A-Z]+", reference).group()
    number = 0
    for letter in letters:
        number = number * 26 + ord(letter) - ord("A") + 1
    return number - 1


def _text(element: ET.Element) -> str:
    return "".join(t.text or "" for t in element.iter(f"{{{_MAIN}}}t"))


def read_sheet(path: Path, name: str) -> list[list[str]]:
    """The text of each row of one sheet, with empty cells as empty strings."""
    with zipfile.ZipFile(path) as book:
        workbook = ET.fromstring(book.read("xl/workbook.xml"))
        relations = ET.fromstring(book.read("xl/_rels/workbook.xml.rels"))
        targets = {r.get("Id"): r.get("Target") for r in relations.iter(f"{{{_PACKAGE}}}Relationship")}
        sheet = next(s for s in workbook.iter(f"{{{_MAIN}}}sheet") if s.get("name") == name)
        target = targets[sheet.get(f"{{{_RELS}}}id")].lstrip("/")
        member = target if target.startswith("xl/") else str(PurePosixPath("xl") / target)
        shared = [_text(si) for si in ET.fromstring(book.read("xl/sharedStrings.xml")).iter(f"{{{_MAIN}}}si")]
        root = ET.fromstring(book.read(member))
    rows = []
    for row in root.iter(f"{{{_MAIN}}}row"):
        cells: dict[int, str] = {}
        for cell in row.iter(f"{{{_MAIN}}}c"):
            kind = cell.get("t")
            if kind == "inlineStr":
                value = _text(cell)
            else:
                v = cell.find(f"{{{_MAIN}}}v")
                value = "" if v is None or v.text is None else v.text
                if kind == "s" and value:
                    value = shared[int(value)]
            cells[_column(cell.get("r"))] = value
        rows.append([cells.get(i, "") for i in range(max(cells, default=-1) + 1)])
    return rows


# Columns of the sheet "Database", as the sheet "Field descriptors" names them.
COLUMNS = {
    "id": "A",
    "source": "B",
    "analysis_id": "C",
    "location": "D",
    "site": "E",
    "latitude": "J",
    "longitude": "K",
    "position_estimated": "L",
    "error_type": "CJ",
    "dating_method": "CV",
    "age_ka": "CY",
    "age_uncertainty_ka": "CZ",
    "radiocarbon_code": "FE",
    "sampled_age_ka": "HM",
    "prsl": "HN",
    "prsl_low": "HQ",
    "prsl_high": "HR",
    "limit_upper": "IA",
    "limit_lower": "IB",
    "reject_age": "IC",
    "reject_prsl": "IE",
}

# Dating methods whose ages the authors recalculated and give in years before 1950.
RECALCULATED = ("14C", "U/Th")


@dataclass(frozen=True)
class Marker:
    """One row of the sheet "Database", with the fields the atlas uses."""

    id: str
    source: str
    analysis_id: str
    radiocarbon_code: str
    location: str
    site: str
    lat: float
    lon: float
    position_estimated: bool
    dating_method: str
    # The median sampled age of the PRSL calculation where there is one, else the recalculated age.
    age_ka: float | None
    # 2 sigma.
    age_uncertainty_ka: float | None
    # Probabilistic relative sea level (PRSL) and its 2-sigma-like bounds, in metres. The
    # sheet's offset columns (HW, HX) change sign in some rows, so the bounds are read instead.
    prsl: float | None
    prsl_low: float | None
    prsl_high: float | None
    # Limiting data: sea level was somewhere below limit_upper, or above limit_lower.
    limit_upper: float | None
    limit_lower: float | None
    # The authors' own quality control, "yes" and "yes?" both counted.
    rejected: bool


def number(text: str) -> float | None:
    """A cell's number, or None for "n/a", words and empty cells."""
    try:
        return float(text)
    except ValueError:
        return None


def read_markers(path: Path) -> list[Marker]:
    rows = read_sheet(path, DATABASE)
    if rows[0][:3] != ["ID", "Source", "Analysis ID"]:
        raise ValueError(f"{path}: unexpected header {rows[0][:3]}")
    index = {name: _column(letter) for name, letter in COLUMNS.items()}
    markers = []
    for row in rows[1:]:
        if not any(cell.strip() for cell in row):
            continue
        row = row + [""] * (max(index.values()) + 1 - len(row))
        cell = {name: row[i].strip() for name, i in index.items()}
        sampled = number(cell["sampled_age_ka"])
        markers.append(Marker(
            id=cell["id"],
            source=cell["source"].rstrip(". "),
            analysis_id=cell["analysis_id"],
            radiocarbon_code=cell["radiocarbon_code"],
            location=cell["location"],
            site=cell["site"],
            lat=float(cell["latitude"]),
            lon=float(cell["longitude"]),
            position_estimated=cell["position_estimated"].lower() == "yes",
            dating_method=cell["dating_method"],
            age_ka=sampled if sampled is not None else number(cell["age_ka"]),
            age_uncertainty_ka=number(cell["age_uncertainty_ka"]),
            prsl=number(cell["prsl"]),
            prsl_low=number(cell["prsl_low"]),
            prsl_high=number(cell["prsl_high"]),
            limit_upper=number(cell["limit_upper"]),
            limit_lower=number(cell["limit_lower"]),
            rejected=cell["reject_age"].lower().startswith("yes") or cell["reject_prsl"].lower().startswith("yes"),
        ))
    return markers
