"""Today's lesser churches of Milan, on the outlines of OpenStreetMap, without a name: a nave under tiles with a front of brick or
plaster, and a bell tower on most. Only their place and size are known, and florence/churches.py draws lots for the rest."""

from __future__ import annotations

from atlas.derivations.city.today import dice
from atlas.derivations.florence import churches


def minor(rows, heights, old, taken, streets) -> tuple[list[dict], set[str], list[tuple]]:
    out, names, land = churches.minor(rows, heights, old, taken, streets)
    for church in out:
        shape, start = church["shape"], church["phases"][0]["from"]
        rng = dice(f"milan {church['at']}")
        # Most old churches were given a front of plaster in the 17th and 18th centuries.
        shape |= {"kind": "lombarda", "front": "plaster" if start > 1900 or rng.random() < 0.6 else "brick"}
        shape["height"] = round(shape["height"] * 1.12, 1)
        if shape["front"] == "plaster":
            shape["plastered"] = True
        del shape["open"]
        if tower := shape.pop("tower", None):
            shape["towers"] = [tower]
    return out, names, land
