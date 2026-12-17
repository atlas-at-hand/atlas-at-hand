"""Smooth random fields over the city's plane, to give the made-up town its patches and ragged edges.

A town drawn by hand as a few straight lines did not end on them. Its edge moved in and out with the ground, the roads and
the owners, and inside it lay gardens, fields and precincts. A field here is the same for the same seed, so the city is too.
"""

from __future__ import annotations

import numpy as np
from scipy.ndimage import map_coordinates
from scipy.special import ndtr

from atlas.derivations.city import place

# A cubic spline through random values of spread 1 has a spread of about this between them (151/315 for each axis).
SPREAD = 151 / 315


def field(x: np.ndarray, y: np.ndarray, wavelength: float, seed: int) -> np.ndarray:
    """Values of mean 0 and spread about 1 that change over about `wavelength` metres, with a finer half as strong."""
    out = np.zeros(np.shape(x))
    for scale, weight in ((1.0, 1.0), (0.4, 0.5)):
        step = wavelength * scale
        rng = np.random.default_rng([seed, int(step)])
        n = int(2 * place.HALF / step) + 6
        values = rng.standard_normal((n, n))
        gx, gy = (np.asarray(x) + place.HALF) / step + 2, (np.asarray(y) + place.HALF) / step + 2
        out += weight * map_coordinates(values, [gy, gx], order=3, mode="nearest", prefilter=False) / SPREAD
    return out / np.hypot(1.0, 0.5)


def share(x: np.ndarray, y: np.ndarray, wavelength: float, seed: int) -> np.ndarray:
    """The same field as a share between 0 and 1, spread evenly."""
    return ndtr(field(x, y, wavelength, seed))


def warped(x: np.ndarray, y: np.ndarray, reach: float, wavelength: float, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Points moved by up to about `reach` metres, smoothly, so that a straight line through them comes out wavy."""
    return x + reach * field(x, y, wavelength, seed), y + reach * field(x, y, wavelength, seed + 1)
