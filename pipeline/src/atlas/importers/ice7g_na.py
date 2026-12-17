"""ICE-7G_NA (VM7), Peltier group 1-degree files from the Borealis Dataverse.

One netCDF file per slice. The age is only in the file name. Checksums are the
md5 sums the Dataverse API gives for each file. The files carry no land or ice
masks, so `surface_classes` derives them from Topo and stgit.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import xarray as xr

from atlas.fetch import Download
from atlas.surface import classify, to_north_up

SOURCE_ID = "ice-7g_na-vm7-1deg"
_ACCESS = "https://borealisdata.ca/api/access/datafile/"
_NAME = re.compile(r"^I7G_NA\.VM7_1deg\.(\d+(?:\.5)?)\.nc$")

# Slice age in ka: the Dataverse file id and its md5.
_FILES = {
    "0": (116107, "69c20205aa2c2c4d0a14711139dbd714"),
    "0.5": (116091, "40565057c958a5c1fc298bfa7cc1e5ee"),
    "1": (116077, "98ce2f4b3792a6f27ce58faf4e146c04"),
    "1.5": (116109, "4d52d221351b82a3673cea35295cada6"),
    "2": (116114, "3fc81141642214423e7fd5caabebc457"),
    "2.5": (116100, "adcc03859e3ceaec8f433fb253aabb66"),
    "3": (116094, "20f9739001be2f00e2e3a474e0804819"),
    "3.5": (116105, "6f9f9b9125604c2f881380bf3ec356bc"),
    "4": (116083, "a5a0333691bcf2069a35e65cd275c4f7"),
    "4.5": (116101, "336697d2e2b19f13bc89fcf00fdc6ab9"),
    "5": (116092, "1407e21dbfb37f096780e896761a79c0"),
    "5.5": (116087, "e743c0d970e1fc7e356eb41ca9b3fa67"),
    "6": (116088, "66cf323ea238a3ff8c92bb552600896c"),
    "6.5": (116103, "41d53c90b86e5b65fd0e6b98cde0ce58"),
    "7": (116074, "daa9019bbd86009851232baefc20eb7b"),
    "7.5": (116098, "4c27387351958d8ca5f5cc4aa767e72d"),
    "8": (116078, "5767ed51c3469b7b71fc37fe517d098f"),
    "8.5": (116108, "aab7d02b13e25be53a95d836c1928942"),
    "9": (116095, "c778ec1cb458d8b8ff36f5bdd0095a5d"),
    "9.5": (116112, "26bfff68523e94c5ee50e35c51048286"),
    "10": (116093, "d7c10f61a4dabf19dc76fc33b2849857"),
    "10.5": (116082, "f6b33472738af996acd5e608d9d223ad"),
    "11": (116106, "1a7f07868acb6848192a53d20197e411"),
    "11.5": (116096, "ca64bdaf044c69d3a77f2ca9e5c73f6f"),
    "12": (116099, "7794613dffc28086f813835af2621fe4"),
    "12.5": (116073, "7058312f0fc88bc750359cc63d5ef5e7"),
    "13": (116110, "a16123c5d6834275a695232a44ebbaab"),
    "13.5": (116086, "dd2f84612a3fa4a48b89e8722b22dce4"),
    "14": (116085, "b73d7465b4fdf175b436c4f12bb5a524"),
    "14.5": (116102, "647029fe0a1173b9523e82b8f26982ea"),
    "15": (116117, "3fda52baf39a752ed5a47ad0d00808d4"),
    "15.5": (116079, "463a170b4feb35871a9d48eea9f39161"),
    "16": (116116, "b1637f83474eefd5b0a073e0fda25210"),
    "16.5": (116089, "7390e8193cab6842c2974aa8cb1857d8"),
    "17": (116080, "1e9b42fafe979f5fd824a05e5e5b61c2"),
    "17.5": (116084, "a5512f57c4b624a2337086955646b05d"),
    "18": (116104, "09fe15e118fa1e4088453db2a622dbf1"),
    "18.5": (116113, "c0741dcea8e44df4a86a0b9fc762862f"),
    "19": (116081, "fb380338b4a184478e8c625385ea4fd6"),
    "19.5": (116111, "876d62fa1d77043319a8be7c1e0ae0c6"),
    "20": (116119, "be8e73aa907dfe13f98c3834df04ec30"),
    "20.5": (116072, "ee8f30ac3ed4597ec42de3bc413dd188"),
    "21": (116115, "a3c3ca8959c337c831627e5bc096807e"),
    "22": (116118, "c18dc31b34ecf331523c17fdadbfa8fa"),
    "23": (116090, "e97a5c52774e33d52ee4a031dd07fcfa"),
    "24": (116097, "b36d2db0e416cc8685fd713e1c15168d"),
    "25": (116076, "47bdd7f8781bfd60a2a135821c1ddfdf"),
    "26": (116075, "ed04a9e60cfe7ce6a2a06443f1d3e608"),
}

DOWNLOADS = [
    Download(f"I7G_NA.VM7_1deg.{age}.nc", f"{_ACCESS}{file_id}", md5)
    for age, (file_id, md5) in _FILES.items()
]


def slice_age(name: str) -> float:
    """The slice age in ka BP, from a file name such as I7G_NA.VM7_1deg.20.5.nc."""
    match = _NAME.match(name)
    if match is None:
        raise ValueError(f"not an ICE-7G_NA slice file: {name}")
    return float(match.group(1))


@dataclass(frozen=True)
class Slice:
    # Cell centres: latitude ascending, longitude 0.5 to 359.5.
    lat: np.ndarray
    lon: np.ndarray
    # Metres above the slice's sea level: the ice surface on grounded ice, the
    # sea floor under floating ice and ocean.
    topo: np.ndarray
    # Ice thickness in metres.
    stgit: np.ndarray


def read_slice(path: Path) -> Slice:
    with xr.open_dataset(path, decode_times=False) as ds:
        return Slice(
            lat=ds["lat"].values.astype("float64"),
            lon=ds["lon"].values.astype("float64"),
            topo=ds["Topo"].values.astype("float64"),
            stgit=ds["stgit"].values.astype("float64"),
        )


def surface_classes(data: Slice) -> np.ndarray:
    """Ocean, land, grounded and floating ice on the file's grid, south to north from 0 degrees east.

    The files have no masks. Land is where Topo is above sea level and ice where
    stgit is above 0. Topo is the sea floor under floating ice, so ice at or below
    sea level floats.
    """
    land = np.where(data.topo > 0, 100, 0)
    ice = np.where(data.stgit > 0, 100, 0)
    return classify(land, ice)


def north_up(grid: np.ndarray, data: Slice):
    """A grid of the file as a north-up grid from 180 degrees west, with its transform."""
    # File longitudes are cell centres; to_north_up takes west edges.
    return to_north_up(grid, data.lat, data.lon - 180 / len(data.lon))


def model_bedrock(data: Slice) -> np.ndarray:
    """The solid surface: Topo minus the ice thickness under grounded ice, and Topo elsewhere."""
    return np.where((data.stgit > 0) & (data.topo > 0), data.topo - data.stgit, data.topo)
