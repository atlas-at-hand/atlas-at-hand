"""Today's lesser churches of Barcelona, found and dated as Genoa's are (genoa/churches.py), but drawn as Catalan ones: plain stone fronts for
those that the old town got in the Middle Ages, and for the rest a nave under a tiled roof with one tower or a dome."""

from __future__ import annotations

from atlas.derivations.genoa import churches


def catalan(shape: dict) -> dict:
    size = {k: shape[k] for k in ("width", "depth", "height")}
    if shape["kind"] == "ligure":
        return {"kind": "toscana", **size, "front": "stone"}
    out = {"kind": "church", **size, "facade": True}
    if "dome" in shape:
        out["dome"] = {**shape["dome"], "along": -0.22}
    elif "towers" in shape:
        side = shape["tower"]
        out["tower"] = {"x": round((side - shape["width"]) / 2, 1), "y": round((shape["depth"] - side) / 2 - 2, 1), "side": side, "height": shape["towers"]}
    return out


def minor(rows, heights, old, taken, streets) -> tuple[list[dict], set[str], list[tuple]]:
    found, names, land = churches.minor(rows, heights, old, taken, streets)
    return [{**church, "shape": catalan(church["shape"])} for church in found], names, land
