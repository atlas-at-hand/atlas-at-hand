"""The halls, gates and galleries of the Ming palace, after the plan of Beijing's Forbidden City, which copied it.

Only the Meridian Gate, the East Glorious Gate and the stone bases of a few halls are left in Nanjing, so the plan is
Beijing's as OpenStreetMap draws it, moved so that its Meridian Gate lies on Nanjing's and its axis on Nanjing's, and
widened a little to reach the East Glorious Gate. The great halls on the axis are landmarks (content/nanjing), so the
copies under them are left out, and so are the gates that Nanjing has standing.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
import shapely.affinity

from atlas.derivations import city
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.importers import osm_beijing

# The Forbidden City's corners, its Meridian Gate and its Hall of Supreme Harmony, in Beijing.
FORBIDDEN = [(116.386202, 39.920878), (116.3866043, 39.9122127), (116.3953903, 39.912531), (116.3949763, 39.9211913)]
MERIDIAN, AXIS = (116.39101, 39.91226), 116.39081
# Nanjing's Meridian Gate, and how much wider the palace was, from where its East Glorious Gate stands.
WUMEN, WIDER = (118.81239, 32.03954), 1.05
# Gates that Nanjing has as landmarks: the Meridian Gate with its wings, and the east, west and north gates.
LEAVE = {"午门", "东华门", "西华门", "神武门"}
# Within this many metres north of the Meridian Gate stand its wings, which Nanjing's landmark draws.
GATE = 70
# The great halls on the axis, which are landmarks: the plan's halls within this many metres of them are left out.
HALLS, NEAR = (("太和门", "太和殿", "中和殿", "保和殿", "乾清宫")), 30
# Most halls stood until the Qing let the palace fall into ruin, and the Taiping took its stone.
YEARS, ENDS = 1368, (1645, 1700, 1853)


def _plan(data_dir: Path) -> tuple[list, list[str], float, float]:
    """Beijing's palace buildings on Beijing's plane, their names, and the plane's Meridian Gate and axis."""
    with place.visit(place.BEIJING):
        features = city.osm(data_dir, osm_beijing.SOURCE_ID, osm_beijing.FILE)
        walls = shapely.Polygon(FORBIDDEN).buffer(0.0004)
        found = [f for f in features if f.shape.geom_type.endswith("Polygon") and "building" in f.tags
                 and f.tags["building"] not in ("wall", "ruins") and walls.contains(f.shape.centroid)]
        shapes = [place.plane(f.shape) for f in found]
        x0, y0 = place.to_plane(np.array([AXIS]), np.array([MERIDIAN[1]]))
    return shapes, [f.tags.get("name", "") for f in found], float(x0[0]), float(y0[0])


def walls() -> list[list[float]]:
    """The palace's wall in Nanjing, as latitudes and longitudes."""
    with place.visit(place.BEIJING):
        x, y = place.to_plane(*np.array(FORBIDDEN).T)
        x0, y0 = place.to_plane(np.array([AXIS]), np.array([MERIDIAN[1]]))
    return _globe(np.column_stack([(x - x0) * WIDER, y - y0]))


def _globe(points: np.ndarray) -> list[list[float]]:
    x1, y1 = place.to_plane(np.array([WUMEN[0]]), np.array([WUMEN[1]]))
    lon, lat = place.to_globe(points[:, 0] + x1[0], points[:, 1] + y1[0])
    return np.column_stack([lat, lon]).round(6).tolist()


def halls(data_dir: Path, seed: int = 1368) -> list[Building]:
    """The palace's buildings in Nanjing, with their years. Call it while visiting Nanjing."""
    shapes, names, x0, y0 = _plan(data_dir)
    x1, y1 = place.to_plane(np.array([WUMEN[0]]), np.array([WUMEN[1]]))
    axis = [s.centroid for s, n in zip(shapes, names, strict=True) if n in HALLS]
    rng = np.random.default_rng(seed)
    out = []
    for shape, name in zip(shapes, names, strict=True):
        middle = shape.centroid
        if name in LEAVE or middle.y - y0 < GATE or any(middle.distance(hall) < NEAR for hall in axis):
            continue
        moved = shapely.affinity.affine_transform(shape, [WIDER, 0, 0, 1, x1[0] - x0 * WIDER, y1[0] - y0])
        outline = clean(moved, 0.5)
        if outline is None or outline.area < 25:
            continue
        height = float(np.clip(4 + outline.area**0.5 * 0.3, 5, 20))
        end = int(rng.triangular(*ENDS))
        out.append(roofed(Building(outline, "palatial", height, YEARS + int(rng.integers(0, 4)), end, seed=int(rng.integers(1, 32000))), 0.5))
    return out
