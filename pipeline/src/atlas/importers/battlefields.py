"""The ground of the fifteen battles that World at War had told on sites of their own.

One repository per battle. The atlas takes three files from each, at a fixed commit: `battle.yaml`, whose part `terrain` has
the fields, woods, waters, roads and houses of the time, and the relief made from elevation models, as heights with contours and as a picture.
The battles themselves have moved to content/happenings/.
"""

from __future__ import annotations

from atlas.fetch import Download

SOURCE_ID = "battlefields-2026"
COMMITS = {
    "agincourt-1415": "8d0ea5082606b1e3a8cb9b7283f6c688eba43830",
    "balaclava-1854": "83cd6fbefbfc1a39d8707bf02eefc1b4d55b9b4c",
    "cannae-216bce": "ec4eadbb650dae523f394a2f153d8b39bf03bfa0",
    "gettysburg-1863": "5706be69edff5cbc41bf488de9c3ab0c05e2e45f",
    "hastings-1066": "e28128e0f81a164bbb65346a5d5648fbb5fac3e6",
    "lutzen-1632": "c00204d62bab9c6af379db41c295e0f7e7546945",
    "marathon-490bce": "3c47d31f8275567b86b63c3208bc10378d9763d8",
    "midway-1942": "e25d7562a5d948e32cd51dd65846f99fc29f6660",
    "narva-1700": "d6c7f95e1f4811d0c02832ce20dfea435e1aed9a",
    "normandy-1944": "986e580ea1275e933b50061bcafe24d3c11c6dde",
    "poltava-1709": "15263096123f53a0cd0f6425635ae9ab38348b14",
    "sekigahara-1600": "0f5d862d23e34d7485fb64080741700e61cc6551",
    "trafalgar-1805": "a79f0632d7b32e198cf1d9e44a11d0ebaadf17cb",
    "vienna-1683": "04cb41a64463a02082177666a76904ba61ea57d6",
    "waterloo-1815": "d98929b3fdb906a80fa38da83f65b5d00854e2ac",
}
FILES = ("battle.yaml", "terrain/terrain.json", "terrain/hillshade.png")


def name_of(battle: str, file: str) -> str:
    return f"{battle}-{file.rpartition('/')[2]}"


DOWNLOADS = [
    Download(name_of(battle, file), f"https://raw.githubusercontent.com/matsakelarsson/waw-battle-{battle}/{commit}/{file}", None)
    for battle, commit in COMMITS.items() for file in FILES
]
