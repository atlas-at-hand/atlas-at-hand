"""The ground of El Tajín: INEGI's bare ground every 5 metres, and the levels that the builders made.

INEGI's charts cover the city, Papantla, the land south of them and Poza Rica. The rest comes from Copernicus's model of
the surface, lowered under woods and houses and moved to meet INEGI's (city/terrain.py). INEGI's program took the
pyramids for buildings and left them out, so they stand on this ground as landmarks. The plazas and terraces are set
level by hand (`levels` in content/el_tajin/geography.yaml) at the heights that INEGI's model has there.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np

from atlas.derivations import city
from atlas.derivations.city import ground, place, terrain
from atlas.derivations.mexico_city.work import spread
from atlas.fetch import raw_path
from atlas.importers import copernicus_dem, inegi_ground

# A plaza's edge slopes down to the ground beside it over this many metres.
EDGE = 7.0


def bare(data_dir: Path) -> ground.Ground:
    """Today's ground without houses and trees. It is kept in data/derived by the checksums of the files it comes from."""
    files = city.lock(inegi_ground.EL_TAJIN).files
    sums = "".join(f.sha256 for source in (inegi_ground.EL_TAJIN, copernicus_dem.SOURCE_ID) for f in city.lock(source).files)
    kept = data_dir / "derived" / f"{place.here().id}-ground-{hashlib.sha256(sums.encode()).hexdigest()[:12]}.npz"
    if kept.exists():
        with np.load(kept) as saved:
            return ground.Ground(saved["all"], saved["inner"])
    read = spread(lambda i: inegi_ground.read(raw_path(data_dir, files[i].sha256)), len(files))
    measured = ground.heights([ground.Raster(heights, corner, inegi_ground.CRS, inegi_ground.STEP) for heights, corner in read], gaps=True)
    found = terrain.with_copernicus(measured, data_dir)
    kept.parent.mkdir(parents=True, exist_ok=True)
    np.savez(kept, all=found.all, inner=found.inner)
    return found


def levelled(heights: ground.Ground, levels: list[dict]) -> ground.Ground:
    """The ground with the plazas and terraces of the city, each at its height above the sea."""
    return ground.levelled(heights, [(place.area(entry["area"]), entry["height"]) for entry in levels], margin=EDGE)
