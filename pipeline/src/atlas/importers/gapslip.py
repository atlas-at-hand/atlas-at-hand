"""GAPSLIP V2.1, the Global Archive of Paleo Sea Level Indicators and Proxies.

One Zenodo zip of the GitHub repository. The records are spread over one
folder per location, sea_level_data/<Region>/<Location>/, each holding the
compiled spreadsheet data.ods and the generated, headerless calibrated.txt.
read_calibrated reads every calibrated.txt as delivered. Quirks are in
.claude/skills/source-import/SKILL.md.
"""

from __future__ import annotations

import csv
import io
import zipfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from atlas.fetch import Download

SOURCE_ID = "gapslip-2.1"
ZIP_NAME = "paleo_sea_level-V2.1.zip"

DOWNLOADS = [
    Download(
        ZIP_NAME,
        "https://zenodo.org/api/records/10121689/files/evangowan/paleo_sea_level-V2.1.zip/content",
        "30ac2ae6e3c508c6ac6708a6e1877286",
    ),
]

# calibrated.txt has no header. The names follow the provider's scripts.
CALIBRATED_COLUMNS = (
    "sample_code",
    "latitude",
    "longitude",
    "median_age",
    "age_uncertainty",
    "indicator_type",
    "rsl",
    "rsl_upper",
    "rsl_lower",
    "references",
)

# indicator_type values. The files write them as both "0" and "0.0".
INDEX_POINT = 0
MARINE_LIMITING = -1
TERRESTRIAL_LIMITING = 1

# Global deep-sea proxy estimates, not local sea-level indicators.
PROXY_REGION = "Proxy_Based_Sea_Level"

# Records that came into GAPSLIP from data sets deposited under a non-commercial
# licence, by the BibTeX key each such row cites in its references. They stay out
# of everything published until the author says they may be passed on
# (docs/permission-requests.md). The other regional sets checked are open.
NON_COMMERCIAL = {
    # Mendeley Data 10.17632/9878ptjg5m, CC BY-NC 3.0. All 605 rows of Eurasian_Arctic.
    "BaranskayaEtal2018": "Baranskaya et al. 2018, Russian Arctic, CC BY-NC 3.0",
    # SEAMIS, Mendeley Data 10.17632/mr247yy42x, CC BY-NC 3.0. 445 of the 611 rows of Southeast_Asia.
    "MannEtal2019": "Mann et al. 2019, SEAMIS, CC BY-NC 3.0",
}

# The only Dating_Method value the provider calibrates. Those ages count from
# 1950. Every other method's age is copied from its publication unchanged, with
# an undocumented epoch.
RADIOCARBON = "radiocarbon"

_TABLE = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
_TEXT = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"
# Trailing empty cells repeat thousands of times. No real column repeats more.
_MAX_REPEAT = 64


@dataclass(frozen=True)
class CalibratedRow:
    region: str
    location: str
    # The calibrated.txt path inside the zip.
    member: str
    values: dict[str, str]


def read_calibrated(zip_path: Path) -> list[CalibratedRow]:
    """Every non-blank row of every calibrated.txt, with values left as strings."""
    rows = []
    with zipfile.ZipFile(zip_path) as archive:
        for member in sorted(archive.namelist()):
            path = PurePosixPath(member)
            if path.name != "calibrated.txt" or "sea_level_data" not in path.parts:
                continue
            parts = path.parts[path.parts.index("sea_level_data") + 1 :]
            region, location = parts[0], "/".join(parts[1:-1])
            text = io.TextIOWrapper(archive.open(member), encoding="utf-8", errors="strict")
            for fields in csv.reader(text, delimiter="\t"):
                if not any(field.strip() for field in fields):
                    continue
                if len(fields) != len(CALIBRATED_COLUMNS):
                    raise ValueError(f"{member}: expected {len(CALIBRATED_COLUMNS)} columns, got {len(fields)}")
                rows.append(CalibratedRow(region, location, member, dict(zip(CALIBRATED_COLUMNS, fields))))
    return rows


def references(row: CalibratedRow) -> list[str]:
    """The row's BibTeX keys, which the file separates with commas."""
    return [key.strip() for key in row.values["references"].split(",") if key.strip()]


def withheld(row: CalibratedRow) -> str | None:
    """Why the row may not be published, or None when it may."""
    return next((NON_COMMERCIAL[key] for key in references(row) if key in NON_COMMERCIAL), None)


def read_ods_rows(data: bytes) -> list[list[str]]:
    """The text of each non-empty row in the first sheet of an ODS file."""
    with zipfile.ZipFile(io.BytesIO(data)) as ods:
        root = ET.fromstring(ods.read("content.xml"))
    table = next(root.iter(f"{{{_TABLE}}}table"))
    rows = []
    for row in table.iter(f"{{{_TABLE}}}table-row"):
        cells: list[str] = []
        for cell in row:
            if cell.tag not in (f"{{{_TABLE}}}table-cell", f"{{{_TABLE}}}covered-table-cell"):
                continue
            repeat = min(int(cell.get(f"{{{_TABLE}}}number-columns-repeated", "1")), _MAX_REPEAT)
            text = "\n".join("".join(p.itertext()) for p in cell.iter(f"{{{_TEXT}}}p"))
            cells.extend([text] * repeat)
        while cells and not cells[-1].strip():
            cells.pop()
        if cells:
            rows.append(cells)
    return rows


def read_dating_methods(zip_path: Path) -> dict[tuple[str, str], str]:
    """Dating_Method by (calibrated.txt member, LAB_ID), read from each data.ods.

    LAB_ID matches calibrated.txt's sample_code. A LAB_ID that repeats within a
    folder with different methods is left out, so callers treat it as unknown.
    """
    found: dict[tuple[str, str], set[str]] = {}
    with zipfile.ZipFile(zip_path) as archive:
        for member in sorted(archive.namelist()):
            path = PurePosixPath(member)
            if path.name != "data.ods" or "sea_level_data" not in path.parts:
                continue
            rows = read_ods_rows(archive.read(member))
            if not rows:
                continue
            header = [h.strip() for h in rows[0]]
            if "LAB_ID" not in header or "Dating_Method" not in header:
                raise ValueError(f"{member}: no LAB_ID or Dating_Method column")
            lab, method = header.index("LAB_ID"), header.index("Dating_Method")
            calibrated = str(path.parent / "calibrated.txt")
            for row in rows[1:]:
                row = row + [""] * (len(header) - len(row))
                found.setdefault((calibrated, row[lab].strip()), set()).add(row[method].strip())
    return {key: next(iter(methods)) for key, methods in found.items() if len(methods) == 1}
