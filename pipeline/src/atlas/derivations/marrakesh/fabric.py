"""The houses of Marrakesh before today's, of which nobody knows each, so they are estimates (city/quarters.py).

They are laid out as Fez's are (fez/fabric.py): courtyard houses wall to wall between today's lanes in the medina, the
Kasbah and the Mellah, graves outside the gates, and villages of rammed earth on the plain. Only their look differs. The
walls of Marrakesh are plastered in the red ochre that gives the city its name, which a rule of the protectorate kept
for new houses too.
"""

from __future__ import annotations

import dataclasses

import numpy as np

from atlas.derivations.city.buildings import Building

# Fez's looks that become Marrakesh's ochre, with the share of them that do: its courtyard houses, half the houses with
# balconies of the Mellah, and today's plastered houses and blocks of flats.
OCHRE = {"adobe": 1.0, "mudbrick": 1.0, "bayed": 0.5, "khedival": 0.8, "polykatoikia": 0.85, "villa": 0.45, "dusty": 0.4}


def ochre(houses: list[Building], seed: int = 1070) -> list[Building]:
    """The houses in Marrakesh's ochre, all but graves and some of today's villas and bare blocks."""
    rng = np.random.default_rng(seed)
    throws = rng.random(len(houses))
    return [dataclasses.replace(b, kind="marrakshi") if b.paved and throw < OCHRE.get(b.kind, 0.0) else b
            for b, throw in zip(houses, throws, strict=True)]
