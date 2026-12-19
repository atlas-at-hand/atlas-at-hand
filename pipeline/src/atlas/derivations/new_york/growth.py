"""When the town reached each place, on a grid of 20 metres.

The hand-drawn outlines of `growth` (content/new_york/geography.yaml) say by which year the town had reached a place. Between
two outlines the town did not fill in evenly. It grew first along the old roads and avenues, such as the Bowery, the
Bloomingdale Road and Fulton Street in Brooklyn, it thinned out towards its edge, and it left whole blocks open for a while.
So each place takes a year between the outline before and the one that holds it, earlier near a road and near the outline
before, with noise at about 300 and 100 metres, and some blocks wait longer.
"""

import numpy as np
import shapely
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy.ndimage import distance_transform_edt, gaussian_filter

from atlas.derivations.city import place
from atlas.derivations.city.lots import outlines

CELL = 20.0
# Today's larger roads, and the old roads and avenues by name, that the houses lined first.
KINDS = {"trunk", "primary", "secondary"}
NAMES = {"Broadway", "Bowery", "Fulton Street", "Atlantic Avenue", "Flatbush Avenue", "Myrtle Avenue", "Bedford Avenue", "Grand Street",
         "Court Street", "Hudson Street", "Greenwich Street", "Third Avenue", "Second Avenue", "First Avenue", "Eighth Avenue",
         "Sixth Avenue", "Avenue of the Americas", "Ninth Avenue", "Amsterdam Avenue", "Lexington Avenue", "Lenox Avenue",
         "Malcolm X Boulevard", "Frederick Douglass Boulevard", "Saint Nicholas Avenue", "Jamaica Avenue", "Northern Boulevard",
         "Metropolitan Avenue", "Boston Road", "Westchester Avenue", "Fourth Avenue", "Fifth Avenue", "Union Avenue", "Graham Avenue",
         "Manhattan Avenue", "Newark Avenue", "Washington Street", "Smith Street", "Nostrand Avenue"}
# How far a road draws the houses, how much of the time between two outlines it saves, and how strongly the distance from
# the outline before and noise decide the rest. The shares run from before the outline before to after the outline, so
# that houses go up along the roads beyond an outline, and the far side of an outline is not yet full in its year.
REACH, PULL, EDGE, NOISE, SHIFT = 80.0, 0.7, 0.9, 0.7, 0.2
# Towards the far side of an outline single lots and pairs of lots are reached earlier or later than their neighbours, so
# that the houses thin out instead of ending in a line.
SCATTER = 0.8
# Lots a hundred feet deep line both sides of a road.
LOT = 35.0
# The first town filled over its first years, from about 30 houses in 1628 to about 120 in the 1640s, and the ground
# beyond it was not built on before it.
FIRST = 16
# Blocks whose second noise is above this wait most of the time between two outlines more, and up to 25 years more in
# their middle, so that they fill from their edges. The first town, around the fort, had none.
OPEN = 0.8


class Growth:
    """The year the town reached each cell, or none outside the last outline."""

    def __init__(self, entries: list[dict], streets: list[dict], features: list, before: int, seed: int = 1811):
        size = int(2 * place.HALF / CELL)
        frame = from_origin(-place.HALF, place.HALF, CELL, CELL)
        steps = outlines(entries)
        rng = np.random.default_rng(seed)

        def burn(shapes) -> np.ndarray:
            shapes = [s for s in shapes if not s.is_empty]
            if not shapes:
                return np.zeros((size, size), bool)
            return rasterize([(s, 1) for s in shapes], out_shape=(size, size), transform=frame, fill=0, dtype="uint8").astype(bool)

        lines = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and not f.tags.get("tunnel")
                 and (f.tags.get("highway") in KINDS or (f.tags.get("highway") and f.tags.get("name") in NAMES))]
        lines += [shapely.LineString([place.spot(p) for p in s["points"]]) for s in streets]
        road = np.exp(-np.maximum(distance_transform_edt(~burn(lines)) * CELL - LOT, 0) / REACH)

        def noise(sigma: float) -> np.ndarray:
            field = gaussian_filter(rng.standard_normal((size, size)), sigma)
            return np.argsort(np.argsort(field, axis=None)).reshape(size, size) / field.size

        wavy = 0.65 * noise(15) + 0.35 * noise(5)
        wavy = np.argsort(np.argsort(wavy, axis=None)).reshape(size, size) / wavy.size
        blocks, lots = noise(6), noise(0.8)

        years = np.full((size, size), np.nan, np.float32)
        last, held = steps[0][0] - before, np.zeros((size, size), bool)
        for index, (year, shape) in enumerate(steps):
            inside = burn([shape])
            new = inside & ~held
            out = distance_transform_edt(inside)
            if held.any():
                near = distance_transform_edt(~held)
                edge = near / (near + out)
            else:
                edge = 1 - np.clip(out * CELL / 150, 0, 1)
            span = max(year - last, FIRST) if index == 0 else year - last
            share = EDGE * edge + NOISE * wavy - PULL * road - SHIFT + SCATTER * edge * (lots - 0.4)
            share = np.clip(share, -0.5 if index > 1 else 0.1 * index, 1.5) + np.where((blocks > OPEN) & held.any(), 0.8 + (blocks - OPEN) / (1 - OPEN) * 25 / span, 0)
            years[new] = (last + span * share)[new]
            last, held = year, inside
        self.years = years
        self.size = size

    def year(self, at: shapely.Point) -> int | None:
        col, row = int((at.x + place.HALF) // CELL), int((place.HALF - at.y) // CELL)
        if not (0 <= row < self.size and 0 <= col < self.size):
            return None
        found = self.years[row, col]
        return None if np.isnan(found) else round(float(found))
