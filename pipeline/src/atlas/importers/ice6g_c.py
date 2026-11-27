"""ICE-6G_C (VM5a), PMIP4 10-arc-minute files.

One netCDF file per slice. The age is only in the file name. Checksums are
the md5 sums on the PMIP4 ICE-6G_C page.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import xarray as xr

from atlas.fetch import Download

SOURCE_ID = "ice-6g_c-vm5a-pmip4-10min"
_SHAREBOX = "https://sharebox.lsce.ipsl.fr/index.php/s/1RSwVf7afj38cmG/download?path=%2F&files="
_NAME = re.compile(r"^I6_C\.VM5a_10min\.(\d+(?:\.5)?)\.nc$")

_MD5 = {
    "0": "5ba8c0df48a12132238ffcbf675578e0", "0.5": "85ab7bf8b90ce0567ada52368c11ddd8",
    "1": "c35409318de8d68a8e0731915897e8cd", "1.5": "adefdf757b495b0701470ee10539ba2b",
    "2": "c212e04194ffa3deca47e19d206521fb", "2.5": "5d4194ae75b1d7f5427809f3bc15de0b",
    "3": "1e39cba575afc871f8017f04154b4dd8", "3.5": "1371cc7980cc7f58c6d095b906781dc2",
    "4": "cc1b10682a3aad6fece52fa64df7053b", "4.5": "10fa8a511560c8f422c5a49aee3490a4",
    "5": "6e2c7e647dd3870f633f5523fec451eb", "5.5": "cb0e2c9ed3d344b0e9f46b8bab2261d6",
    "6": "d75beb9612b3281adf48c2c1556e80ed", "6.5": "59f0986a7718bf2501a56f4d78aa82e2",
    "7": "6286cc8b473a8b9eb518d198313165b6", "7.5": "f322a34a64ac22dfac51f51a09de10b2",
    "8": "2e79dd041bd2bb6a2a4cdc60e721bfa1", "8.5": "efdc2808b7b89ca87817f5ec5da70d17",
    "9": "dd88ee2889bf4f63ac376ec697d9ad83", "9.5": "24743df87baf8553526fdc36575e50a1",
    "10": "061a5facad371878e23abf268185e35a", "10.5": "160b84499c8bf45015bdbf9dabbac153",
    "11": "7c01dcc26051ad7c326ac9051c4c405a", "11.5": "6d7161ac4ea2e712b6f9663e5fe21179",
    "12": "e742322517320d9ff61c5d9fca8e25b9", "12.5": "a7b16f877df9cdf62d4cc2088d8ab2eb",
    "13": "429ed0b9eaceaffda43523e011c01fae", "13.5": "e3fb84ae29042592369f260d34b85fea",
    "14": "832d4e842fc65dc8e07af40ba551e368", "14.5": "55ddce7c9e237e17a0fa648cd11deddc",
    "15": "b6b0a51ff9cfc3f30532e6c0e49592bf", "15.5": "a47a49626b6778fa387ccc78831a0025",
    "16": "257b8cd456c7936d2daf4383e92690fe", "16.5": "6c1fe398efeeed143c47d150f0dfeba4",
    "17": "90981cc37069758307d8cdeca9f6b1de", "17.5": "f22013d948a4fdd85d8f476574ddab51",
    "18": "f4dbbd2742d920e5c0bd324f190885d1", "18.5": "7a95dc97c4818db719bc1e0008889883",
    "19": "2a6064e417d0b2242956be4ffc4d75f6", "19.5": "0337c11ea0c15a565d942eec83dce645",
    "20": "516a3530681ba4a7963a5c31a857274f", "20.5": "28bfdccdb9da24aafa5a999ff11e0ee5",
    "21": "9443668583800099ce9e865be90e4ad6", "22": "dabcbabf06211ccf6bdcdf306a85d3cc",
    "23": "da0268feca9fa4d2f2c479e38a72b197", "24": "78b35dd7d1c2d7b39c8eb37feef8ca9b",
    "25": "f51db17bc0f90392464df9a0fb83bf59", "26": "489570ddeadd55b3887b43d89f1abfad",
}

DOWNLOADS = [
    Download(f"I6_C.VM5a_10min.{age}.nc", f"{_SHAREBOX}I6_C.VM5a_10min.{age}.nc", md5)
    for age, md5 in _MD5.items()
]


def slice_age(name: str) -> float:
    """The slice age in ka BP, from a file name such as I6_C.VM5a_10min.20.5.nc."""
    match = _NAME.match(name)
    if match is None:
        raise ValueError(f"not an ICE-6G_C 10-minute slice file: {name}")
    return float(match.group(1))


@dataclass(frozen=True)
class Slice:
    lat: np.ndarray
    lon: np.ndarray
    # Metres above the slice's sea level: the ice surface on grounded ice, the
    # sea floor under floating ice and ocean.
    topo: np.ndarray
    # Land fraction, 0 or 100. Excludes floating ice.
    sftlf: np.ndarray
    # Ice fraction, 0 or 100. Includes floating ice.
    sftgif: np.ndarray


def read_slice(path: Path) -> Slice:
    with xr.open_dataset(path, engine="scipy", decode_times=False) as ds:
        return Slice(
            lat=ds["lat"].values.astype("float64"),
            lon=ds["lon"].values.astype("float64"),
            topo=ds["Topo"].values.astype("float32"),
            sftlf=ds["sftlf"].values,
            sftgif=ds["sftgif"].values,
        )
