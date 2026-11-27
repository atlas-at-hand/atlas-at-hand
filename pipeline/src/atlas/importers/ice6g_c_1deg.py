"""ICE-6G_C (VM5a), Peltier group 1-degree files.

The only ICE-6G_C files with ice thickness (stgit). The provider site fails
TLS verification and publishes no checksums, so the files come from Wayback
Machine captures of the provider URLs. CAPTURES maps each slice age to its
capture timestamp, so the exact copy is pinned.
"""

from __future__ import annotations

import gzip
import io
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import xarray as xr

from atlas.fetch import Download

SOURCE_ID = "ice-6g_c-vm5a-1deg"
_PROVIDER = "https://www.atmosp.physics.utoronto.ca/~peltier/datasets/Ice6G_C_VM5a"
_NAME = re.compile(r"^I6_C\.VM5a_1deg\.(\d+(?:\.5)?)\.nc\.gz$")

CAPTURES = {
    "0": "20250806192055",
    "0.5": "20250806192051",
    "1": "20250806192049",
    "1.5": "20250806192047",
    "2": "20250806192044",
    "2.5": "20250806192040",
    "3": "20250806192037",
    "3.5": "20250806192032",
    "4": "20250806192024",
    "4.5": "20250806192021",
    "5": "20250806192017",
    "5.5": "20250806192014",
    "6": "20250806192009",
    "6.5": "20250806192007",
    "7": "20250806192003",
    "7.5": "20250806192001",
    "8": "20250806191959",
    "8.5": "20250806191952",
    "9": "20250806191949",
    "9.5": "20250806191946",
    "10": "20250806191942",
    "10.5": "20250806191939",
    "11": "20250806191936",
    "11.5": "20250806191933",
    "12": "20250806191931",
    "12.5": "20250806191928",
    "13": "20250806191925",
    "13.5": "20250806191912",
    "14": "20250806191909",
    "14.5": "20250806191906",
    "15": "20250806191902",
    "15.5": "20250806191857",
    "16": "20250806191855",
    "16.5": "20250806191850",
    "17": "20250806191843",
    "17.5": "20250806191839",
    "18": "20250806191836",
    "18.5": "20250806191827",
    "19": "20250806191817",
    "19.5": "20250806191814",
    "20": "20250806191812",
    "20.5": "20250806191808",
    "21": "20250806191804",
    "22": "20250806191757",
    "23": "20250806191753",
    "24": "20250806191750",
    "25": "20250806191746",
    "26": "20250806191741",
}

DOWNLOADS = [
    Download(
        f"I6_C.VM5a_1deg.{age}.nc.gz",
        f"https://web.archive.org/web/{timestamp}id_/{_PROVIDER}/I6_C.VM5a_1deg.{age}.nc.gz",
        None,
    )
    for age, timestamp in CAPTURES.items()
]


def slice_age(name: str) -> float:
    """The slice age in ka BP, from a file name such as I6_C.VM5a_1deg.20.5.nc.gz."""
    match = _NAME.match(name)
    if match is None:
        raise ValueError(f"not an ICE-6G_C 1-degree slice file: {name}")
    return float(match.group(1))


@dataclass(frozen=True)
class Slice:
    lat: np.ndarray
    lon: np.ndarray
    # Surface altitude on land and grounded ice; bathymetry under ocean and ice shelves.
    topo: np.ndarray
    # Ice thickness in metres.
    stgit: np.ndarray
    # Land and ice fractions in percent. Fractional at 1 degree.
    sftlf: np.ndarray
    sftgif: np.ndarray


def read_slice(path: Path) -> Slice:
    data = gzip.decompress(path.read_bytes())
    with xr.open_dataset(io.BytesIO(data), engine="scipy", decode_times=False) as ds:
        return Slice(
            lat=ds["lat"].values.astype("float64"),
            lon=ds["lon"].values.astype("float64"),
            topo=ds["Topo"].values.astype("float64"),
            stgit=ds["stgit"].values.astype("float64"),
            sftlf=ds["sftlf"].values.astype("float64"),
            sftgif=ds["sftgif"].values.astype("float64"),
        )
