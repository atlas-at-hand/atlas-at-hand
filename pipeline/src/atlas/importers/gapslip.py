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
