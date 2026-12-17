"""The city of Berlin, from the villages of the Bronze Age to today, for the map close up (atlas/derivations/city).

The State of Berlin's open data give most of it: today's buildings with their heights and roofs, the age of the houses
of each block (modern.py), the maps of the historic middle from 1650 to 1945 with the town wall, the fortress and the
damage of the war (maps.py, fabric.py), the water of each map (waters.py), the Wall with its strip, and the bare ground.
The landmarks, the stages and what the data leave open are written by hand in content/berlin.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import rasterio
import shapely
import shapely.prepared
from affine import Affine
from rasterio.enums import Resampling
from rasterio.features import rasterize
from scipy import ndimage
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.berlin import fabric, modern, waters
from atlas.derivations.berlin.maps import Maps
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import Building, write
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.paris.fabric import until
from atlas.fetch import raw_path
from atlas.importers import berlin_gdi, copernicus_dem, dgm_berlin, ghsl_built, osm_brandenburg
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_brandenburg.SOURCE_ID, berlin_gdi.SOURCE_ID, dgm_berlin.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID)
NAMES = [{"name": "The Spree valley", "until": 1237}, {"name": "Berlin and Cölln", "until": 1710}]
# Houses from before this year pave the ground from their first year to their last: the settlements before the towns.
LATER = 1200
# The quarters of East Berlin, 1949 to 1990, by today's names.
EAST = {"Adlershof", "Altglienicke", "Alt-Hohenschönhausen", "Alt-Treptow", "Baumschulenweg", "Biesdorf", "Blankenburg", "Blankenfelde",
        "Bohnsdorf", "Buch", "Falkenberg", "Fennpfuhl", "Französisch Buchholz", "Friedrichsfelde", "Friedrichshagen", "Friedrichshain", "Grünau",
        "Heinersdorf", "Hellersdorf", "Johannisthal", "Karlshorst", "Karow", "Kaulsdorf", "Köpenick", "Lichtenberg", "Mahlsdorf", "Malchow",
        "Marzahn", "Mitte", "Neu-Hohenschönhausen", "Niederschöneweide", "Niederschönhausen", "Oberschöneweide", "Pankow", "Plänterwald",
        "Prenzlauer Berg", "Rosenthal", "Rummelsburg", "Stadtrandsiedlung Malchow", "Wartenberg", "Weißensee", "Wilhelmsruh"}
# The railways and the years their lines opened. Others take RAIL.
RAILWAYS = {"Stammbahn": 1838, "Anhalter Bahn": 1841, "Stettiner Bahn": 1842, "Niederschlesisch-Märkische Eisenbahn": 1842, "Berlin-Hamburger Bahn": 1846,
            "Bahnstrecke Berlin–Görlitz": 1866, "Ostbahn": 1867, "Preußische Ostbahn": 1867, "Berliner Ringbahn": 1877, "Dresdner Bahn": 1875,
            "Berliner Stadtbahn": 1882, "Kremmener Bahn": 1893, "Wriezener Bahn": 1898, "Heidekrautbahn": 1901, "Goerzbahn": 1908,
            "Berliner Außenring": 1956}
RAIL = 1880
# The kinds of block of the state's survey whose buildings stand far apart: courts of the 1920s, rows and estates. The
# ground of their blocks counts as built from the decade of their first house, OLD_BLOCK for those before 1901.
SPREAD, OLD_BLOCK = modern.LARGE_COURTS | modern.ROWS_1920S | modern.ESTATES | modern.ROWS_1950S | modern.NEW_FLATS, 1880
# The death strip: rings of bare sand this far apart across its width.
STRIP = 8.0
# How far either side of a railway and of a motorway its embankment or cutting reaches, in metres.
EMBANKMENT = (16.0, 22.0)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, "
    "the rest is a plain reconstruction. Today's buildings have their outlines from OpenStreetMap and their heights and roofs from the State of "
    "Berlin's 3D model. Their years come from its count of the houses of each block by decade: within a block the houses with pitched roofs take "
    "the oldest decades, and the houses of before 1901 of a block share about one age, older near the middle. Outside the city the years come "
    "from satellites. In the historic middle the state's maps of 1650 to 1940 give the built "
    "blocks, along whose edges rows of houses stand from the map that first shows them, and its map of 1945 gives the buildings of the war years "
    "with their damage. The town wall and the fortress are traced from the same maps. Elsewhere the tenements of 1860 to 1918 stand in rows around "
    "courts in the blocks that the state counts as such, where no house of their time stands today. Inside the Ringbahn they also fill the "
    "blocks of the estates, schools and offices after the war, which took their place, and land that has no house in 1940 but built blocks "
    "around it. Villages are rows of farms along their old "
    "streets. The water of the middle is the maps', with today's river from 1850, and elsewhere today's without the canals before they were dug. "
    "The Wall and its strip are the state's map of 1989. The ground is the state's model, with the embankments of railways and motorways "
    "filled in from the ground beside them."
)
UNCERTAINTY = (
    "The heights and outlines of today's buildings are measured. Their years are estimates within the decades that the state counts for each block, "
    "and outside the city they come from satellites. A house before today's is evidence of a built-up block, not of that house: its size, look and "
    "years are estimates. The map of 1945 shows which buildings were destroyed, but not when in the war, and which tenements outside the middle were "
    "bombed is a guess from what replaced them. Inside the Ringbahn, land up to 10 ha with no house in 1940 among built blocks, such as the "
    "parks laid out on bombed blocks, gets tenements by the same rule. Parks larger than 5 ha and squares whose names end in \"platz\" count as "
    "parks of before the war and stay open. The blocks of estates and the railway yards count as built ground from their first year. The ruins stand for a guessed number of years. Villages, the towns of Spandau and Köpenick before "
    "the maps, and the settlements of the Bronze Age and of the Slavs are laid out by rule. Where a map leaves a place out, the map before it "
    "stands in. The ground is today's, with its newer hills of rubble, such as the Teufelsberg."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); Geoportal Berlin: Gebäudehöhen, Gebäudealter, Berliner Mauer, Städtebauliche Entwicklung Berlins seit 1650 in "
    "Karten, ATKIS DGM1 (dl-de/zero-2.0); Copernicus DEM GLO-30 (© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under "
    "COPERNICUS by the European Union and ESA); GHS-BUILT-S R2023A (European Commission, JRC, CC BY 4.0)"
)


def berlin(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.BERLIN):
        return [_berlin(record, data_dir, data_dir / "web" / release)]


def _dgm(data_dir: Path, step: int = 5) -> ground.Raster:
    """The state's tiles of 1 metre, averaged to `step` metres, in one raster with NaN where it has none."""
    lock = city.lock(dgm_berlin.SOURCE_ID)
    east = [e for e, _ in dgm_berlin.TILES]
    north = [n for _, n in dgm_berlin.TILES]
    west, top = min(east) * 1000, (max(north) + 2) * 1000
    size = 2000 // step
    grid = np.full(((top - min(north) * 1000) // step, ((max(east) + 2) * 1000 - west) // step), np.nan, np.float32)
    for e, n in dgm_berlin.TILES:
        with rasterio.open(raw_path(data_dir, lock.get(dgm_berlin.name(e, n)).sha256)) as tile:
            data = tile.read(1, out_shape=(size, size), resampling=Resampling.average, masked=True).filled(np.nan)
        row, column = (top - (n + 2) * 1000) // step, (e * 1000 - west) // step
        grid[row:row + size, column:column + size] = data
    return ground.Raster(grid.astype(float), Affine(step, 0, west, 0, -step, top), dgm_berlin.CRS, step)


def _heights(data_dir: Path) -> ground.Ground:
    """The state's bare ground, and where the corners of the square lie in Brandenburg, the bare ground estimated from
    Copernicus, moved to meet it."""
    measured = ground.heights([_dgm(data_dir)], gaps=True)
    estimated = terrain.bare(ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID)), shapely.Polygon())
    grids = []
    for have, fill in ((measured.all, estimated.all), (measured.inner, estimated.inner)):
        missing = np.isnan(have)
        if not missing.any():
            grids.append(have)
            continue
        # Copernicus lies a little apart from the state's ground: move it by the middle difference near the edge, and
        # blend the two over ten cells.
        near = ndimage.binary_dilation(missing, iterations=8) & ~missing
        shift = float(np.median(have[near] - fill[near])) if near.any() else 0.0
        part = np.clip(ndimage.distance_transform_edt(~missing) / 10, 0, 1)
        grids.append(np.where(missing, fill + shift, np.nan_to_num(have) * part + (fill + shift) * (1 - part)))
    return ground.Ground(*grids)


def _without_embankments(heights: ground.Ground, features: list[Feature], water: shapely.Geometry) -> ground.Ground:
    """The state's model has the embankments and cuttings of today's railways and motorways, which would cross the
    fields of earlier ages as straight ridges and trenches. The ground along them is filled in from both sides."""
    lines = [place.plane(f.shape).buffer(EMBANKMENT[1] if f.tags.get("highway") else EMBANKMENT[0]) for f in features
             if f.shape.geom_type == "LineString" and not f.tags.get("bridge") and not f.tags.get("tunnel")
             and (f.tags.get("railway") in ("rail", "light_rail", "subway", "disused", "abandoned") or f.tags.get("highway") in ("motorway", "motorway_link", "trunk"))]
    corridor = shapely.union_all(lines).difference(water.buffer(4))
    grids = []
    for grid, half in ((heights.all, place.HALF), (heights.inner, place.INNER)):
        cells = grid.shape[0]
        step = 2 * half / cells
        window = shapely.box(-half, -half, half, half)
        shapes = [p for p in place.polygons(corridor.intersection(window)) if not p.is_empty]
        if not shapes:
            grids.append(grid)
            continue
        inside = rasterize(shapes, (cells, cells), transform=Affine(step, 0, -half, 0, -step, half), all_touched=True).astype(bool)
        filled = np.where(inside, 0.0, grid)
        weight = (~inside).astype(float)
        # Spread the ground beside the corridor into it, more widely where it is far from either side.
        for sigma in (1, 2, 4, 8, 16):
            spread = ndimage.gaussian_filter(filled * weight, sigma) / np.maximum(ndimage.gaussian_filter(weight, sigma), 1e-9)
            todo = inside & (weight == 0) & (ndimage.gaussian_filter(weight, sigma) > 0.05)
            filled = np.where(todo, spread, filled)
            weight = np.where(todo, 1.0, weight)
        grids.append(np.where(inside & (weight > 0), filled, grid))
    return ground.Ground(*grids)


def _polygon(features: list[Feature], names: set[str], level: str) -> shapely.Geometry:
    return shapely.union_all([shapely.make_valid(place.plane(f.shape)) for f in features
                              if f.tags.get("boundary") == "administrative" and f.tags.get("admin_level") == level and f.tags.get("name") in names and f.shape.geom_type.endswith("Polygon")])


# The maps whose blocks get trees in their yards, with the year of the map before, about when a block's yards began.
YARD_MAPS = ((1650, 1560), (1750, 1660), (1800, 1750))
# Metres behind the street where the yards begin, and square metres of yard for each tree.
YARD_DEPTH, YARD_SPREAD = 13.0, 240.0

# The stations of the southern Ringbahn, from Westkreuz round to Ostkreuz (latitude, longitude). OpenStreetMap names
# only the northern half of the ring's tracks; each of these lies within 50 m of its S-Bahn tracks.
SOUTH_RING = ((52.5013, 13.2835), (52.4963, 13.2903), (52.4886, 13.2999), (52.4797, 13.3119), (52.4777, 13.3286),
              (52.4782, 13.3427), (52.4795, 13.3524), (52.4753, 13.3655), (52.4703, 13.3857), (52.4672, 13.4317),
              (52.4693, 13.4425), (52.4728, 13.4553), (52.4935, 13.4612), (52.5030, 13.4690))


def _ring(features: list[Feature]) -> shapely.Geometry:
    """The ground inside the Ringbahn, which the tenements filled before 1918. The ring is nearly convex, and its gaps
    in OpenStreetMap do not matter to the hull around it."""
    lines = [place.plane(f.shape) for f in features if f.tags.get("railway") == "rail" and f.tags.get("name") == "Berliner Ringbahn" and f.shape.geom_type == "LineString"]
    south = [place.plane(shapely.Point(lon, lat)) for lat, lon in SOUTH_RING]
    return shapely.convex_hull(shapely.union_all([*lines, *south])).buffer(100)


def _walls(geography: dict, maps: Maps, data_dir: Path) -> None:
    """Give the walls of the geography their lines: the town wall and the fortress from the maps, and the Wall from
    the state's map of the border."""
    lock = city.lock(berlin_gdi.SOURCE_ID)
    hull = shapely.convex_hull(shapely.union_all(maps.walls[1690])).buffer(-160)
    out = []
    for wall in geography["walls"]:
        found = []
        if "map" in wall:
            found = maps.walls[wall["map"]]
            if wall["map"] == 1690:
                # Lines well inside the fortress are what was left of the town wall, and outlines of buildings.
                found = [line for line in found if not hull.contains(line.interpolate(0.5, normalized=True))]
        elif "wall" in wall:
            found = [piece for row in berlin_gdi.read(lock, data_dir, wall["wall"]) for piece in shapely.get_parts(place.plane(row.shape))]
            found = [line.simplify(1.0) for line in found if line.length > 5 and max(map(abs, line.centroid.coords[0])) < place.HALF]
        else:
            out.append(wall)
            continue
        for line in found:
            piece = {key: value for key, value in wall.items() if key not in ("map", "wall")}
            piece["lines"] = [line]
            out.append(piece)
    geography["walls"] = out


def _paved(blocks: modern.Blocks, features: list[Feature]) -> list[tuple]:
    """Ground that the houses alone would leave green, because they stand far apart: the blocks of the estates and rows
    of flats from the decade of their first house, and the railway yards from the year their line opened."""
    years: dict[int, list] = {}
    for shape, kind, counts in zip(blocks.shapes, blocks.types.tolist(), blocks.counts, strict=True):
        if kind in SPREAD and counts.any():
            first = int(np.argmax(counts > 0))
            years.setdefault(modern.DECADES[first][1] if first else OLD_BLOCK, []).append(shape)
    rails = [(place.plane(f.shape), RAILWAYS.get(f.tags.get("name", ""), RAIL)) for f in features
             if f.tags.get("railway") == "rail" and f.shape.geom_type == "LineString" and f.tags.get("name") in RAILWAYS]
    tree = shapely.STRtree([line for line, _ in rails])
    for f in features:
        if f.tags.get("landuse") == "railway" and f.shape.geom_type.endswith("Polygon"):
            yard = place.plane(f.shape)
            near = tree.query(yard, predicate="dwithin", distance=150)
            years.setdefault(min((rails[i][1] for i in near), default=RAIL), []).append(yard)
    return [(shapely.union_all(shapes), year, place.NOW) for year, shapes in years.items()]


def _squares(geography: dict, features: list[Feature]) -> list[tuple]:
    wanted = {s["osm"] for s in geography["squares"] if "osm" in s}
    outlines = {f.id: place.plane(f.shape) for f in features if f.id in wanted and f.shape.geom_type.endswith("Polygon")}
    if missing := wanted - outlines.keys():
        raise ValueError(f"OpenStreetMap has no square {', '.join(sorted(missing))}")
    return [(outlines[s["osm"]] if "osm" in s else place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]


def _bridges(geography: dict, features: list[Feature], river: shapely.Geometry, canals: list) -> None:
    """Earlier bridges take the line of today's, and every road bridge of today over the water has a year: its own, or
    two years after its canal, or the end of the 19th century."""
    pieces: dict[str, list] = {}
    named: dict[str, list] = {}
    roads = set(today.ROADS) | {"residential", "unclassified", "living_street"}
    # A road often keeps its street's name over the bridge, so a named outline of the bridge comes first.
    outlines = [(f.tags["name"], f.shape) for f in features
                if f.tags.get("man_made") == "bridge" and f.tags.get("name") and f.shape.geom_type in ("Polygon", "MultiPolygon")]
    tree = shapely.STRtree([shape for _, shape in outlines])
    for f in features:
        if f.shape.geom_type == "LineString" and f.tags.get("bridge") and f.tags.get("highway") in roads and (name := f.tags.get("name")):
            named.setdefault(name, []).append(place.plane(f.shape))
            inside = tree.query(f.shape.centroid, predicate="within")
            for called in {name, *(outlines[i][0] for i in inside[:1])}:
                pieces.setdefault(called, []).append(place.plane(f.shape))
    for bridge in geography["bridges"]:
        if bridge["like"] not in pieces:
            raise ValueError(f"OpenStreetMap has no bridge {bridge['like']}")
        bridge["shape"] = max(shapely.get_parts(shapely.line_merge(shapely.union_all(pieces[bridge["like"]]))), key=lambda s: s.length)
    years = geography["bridge_years"]
    # Today's bridges are found by the name of their road (landmarks.todays_bridges).
    for name, found in named.items():
        if name in years or "steg" in name.lower():
            continue
        whole = shapely.union_all(found)
        if not whole.intersects(river) or max(map(abs, whole.centroid.coords[0])) > place.HALF * 0.97:
            continue
        dug = [made for made, shape in canals if shape.intersects(whole)]
        years[name] = max(dug) + 2 if dug else 1890


def _death_strip(data_dir: Path, water: shapely.Geometry) -> tuple[shapely.Geometry, list[dict]]:
    """The strip between the walls, and rings of bare sand across it, 1961 to 1990."""
    rows = berlin_gdi.read(city.lock(berlin_gdi.SOURCE_ID), data_dir, "grenzstreifen")
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    strip = shapely.union_all([shapely.make_valid(place.plane(row.shape)) for row in rows]).intersection(window).difference(water)
    out = []
    by = STRIP / 2
    while True:
        inner = strip.buffer(-by)
        if inner.is_empty:
            break
        for part in place.polygons(inner):
            for ring in [part.exterior, *part.interiors]:
                line = shapely.LineString(ring.coords).simplify(1.5)
                if line.length > 20:
                    out.append({"from": 1961, "to": 1990, "width": STRIP + 2, "surface": "earth", "points": np.round(np.array(line.coords), 1).tolist()})
        by += STRIP
    return strip, out


def _ways(features: list[Feature], water: shapely.Geometry, built: cKDTree, starts: np.ndarray) -> list[dict]:
    """Today's roads, and the railways, each line from the year it opened."""
    nowhere = shapely.prepared.prep(shapely.Polygon())
    out = today.ways([f for f in features if f.tags.get("railway") != "rail"], nowhere, built, starts, rail_from=RAIL, old_from=1700, motorways_from=1958,
                     water=water, tolerance=2.0)
    groups: dict[int, list] = {}
    for f in features:
        if f.tags.get("railway") == "rail":
            groups.setdefault(RAILWAYS.get(f.tags.get("name", ""), RAIL), []).append(f)
    for year, found in sorted(groups.items()):
        out += today.ways(found, nowhere, built, starts, rail_from=year, old_from=year, motorways_from=year, water=water, tolerance=2.0)
    return out


def _along_names(entries: list[dict], features: list[Feature], reach: float = 12_000) -> list[dict]:
    """The old roads as pieces along today's streets of their names."""
    lines: dict[str, list] = {}
    for f in features:
        if f.shape.geom_type == "LineString" and f.tags.get("highway") and (name := f.tags.get("name")):
            lines.setdefault(name, []).append(place.plane(f.shape))
    out = []
    for entry in entries:
        for name in entry.get("names", []):
            found = [s for s in lines.get(name, []) if s.distance(shapely.Point(0, 0)) < reach]
            if not found:
                raise ValueError(f"OpenStreetMap has no street {name}")
            for piece in shapely.get_parts(shapely.line_merge(shapely.union_all(found))):
                if piece.length > 25:
                    lon, lat = place.to_globe(*np.array(piece.simplify(1.5).coords).T)
                    out.append({**entry, "points": np.column_stack([lat, lon]).tolist()})
    return out


def _berlin(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_brandenburg.SOURCE_ID, osm_brandenburg.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    maps = Maps.read(data_dir)
    inside = _polygon(features, {"Berlin"}, "4")
    east = _polygon(features, EAST, "10")
    # Today's houses take minutes, so a forked copy of this process makes them beside the rest. It reads what it needs
    # from SHARED rather than having it sent.
    SHARED.update(features=features, data_dir=data_dir, inside=inside, east=east, taken={e["osm"] for e in entries if "osm" in e})
    making = ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("fork"))
    made_today = making.submit(_today)

    inland, green, fields = city.land(features)
    river = waters.rivers(features)
    canals = waters.dug(features, geography, river)
    water = waters.waters(maps, river, inland, canals)
    first = water.before(water.years[0])
    ground.write_land(folder / "land.webp", inland, [s for s, _ in green], fields)
    drawing = ThreadPoolExecutor(1)
    earlier = drawing.submit(shores.write, folder, water)

    heights = _without_embankments(_heights(data_dir), features, shapely.union_all([first, river]))
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = _squares(geography, features)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    _walls(geography, maps, data_dir)
    _bridges(geography, features, river, canals)
    lines = landmarks.lines(geography, features, heights, river)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]
    strip, sand = _death_strip(data_dir, river)

    found, standing = made_today.result()
    making.shutdown()
    wet = shapely.union_all([first, river]).buffer(3)
    walled = shapely.convex_hull(shapely.union_all(maps.walls[1650])) if maps.walls[1650] else shapely.Polygon()
    ring, drawn = _ring(features), shapely.union_all(list(maps.drawn.values()))
    SHARED.update(found=found, maps=maps, wet=wet, walled=walled, geography=geography, ring=ring, drawn=drawn)
    with ProcessPoolExecutor(6, mp_context=multiprocessing.get_context("fork")) as pool:
        jobs = {name: pool.submit(_part, name) for name in ("window", "1945", "tenements", "towns", "villages", "early")}
        made = {name: job.result() for name, job in jobs.items()}
    SHARED.clear()
    land = [*taken, *squares]
    standing = landmarks.cleared(standing, land)
    footprints, bombed_1945 = made["1945"]
    tenements, bombed = made["tenements"]
    filling = fabric.gaps([*standing, *made["window"], *footprints, *tenements, *made["towns"], *made["villages"]], ring, features, wet)
    more, also = fabric.tenements(filling, ring, drawn, found, wet, seed=1943)
    tenements, bombed = [*tenements, *more], [*bombed, *also]
    old = until([*made["window"], *made["towns"], *made["villages"]], [*standing, *footprints, *tenements], [])
    shells = fabric.ruins([*bombed_1945, *bombed])
    walls = [*strips, (strip, 1961, 1990)]
    before = landmarks.cleared([b for b in [*old, *footprints, *tenements, *shells, *made["early"]] if b.end - b.start >= 2], [*land, *walls])
    standing = landmarks.cleared(standing, walls)
    houses = [*standing, *before]
    ground.write_cover(folder / "cover.webp", houses, [*squares, *_paved(modern.Blocks.read(data_dir), features)], later=LATER)

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    roads = _ways(features, river.buffer(-3), cKDTree(middles), starts)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1870) + 6) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 7000]
    streets = _along_names(geography["streets"], features)
    avenues += [(place.line(s["points"]), place.year(s["from"]) + 3) for s in streets if s.get("trees")]
    planted = _trees(green, avenues, maps, walled, shapely.union_all([first, *inland]), houses + city.taken_land([*taken, (strip, 1961, 1990)]))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(streets, first.buffer(4)), *roads, *sand],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Berlin", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today, {len(footprints):,} of 1945, {len(tenements):,} tenements, {len(old):,} older, {len(shells):,} ruins, "
          f"{len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def _trees(green: list, avenues: list, maps: Maps, walled: shapely.Geometry, water: shapely.Geometry, buildings: list[Building]) -> np.ndarray:
    """The pine woods of the Grunewald, Tegel, Spandau and Köpenick, the Tiergarten, today's parks, the avenues, and the
    trees in the yards of the old town."""
    trees = Planting(water, buildings, seed=1640)
    rng, add = trees.rng, trees.add
    # Fruit trees and limes in the yards behind the rows of the maps' blocks, until back houses and wings filled the
    # lots. Inside the town wall from the town's first years, outside it from about when the map before shows the block.
    done = shapely.Polygon()
    for year, before in YARD_MAPS:
        yards = maps.built[year].difference(done).buffer(-YARD_DEPTH)
        done = done.union(maps.built[year])
        points = scatter(yards, int(yards.area / YARD_SPREAD), rng)
        inside = shapely.contains_xy(walled, points[:, 0], points[:, 1]) if len(points) else np.zeros(0, bool)
        for (x, y), old in zip(points, inside, strict=True):
            start = int(rng.integers(1240, 1320)) if old else int(rng.integers(before, year))
            add(x, y, rng.uniform(5, 11), "round", start, int(rng.integers(1780, 1880)))
    tiergarten = shapely.box(*place.spot([52.5095, 13.3360])[::1], *place.spot([52.5205, 13.3770]))
    young = []
    for shape, dense in green:
        at = shape.representative_point()
        away = float(np.hypot(at.x, at.y))
        if dense <= 230 and away > 5000 and shape.area > 200_000:
            # The forests on the sandy plateaus are older than the city: pine, with some oak and birch.
            for x, y in scatter(shape, int(shape.area / (dense * 1.8)), rng):
                add(x, y, rng.uniform(14, 24), "pine" if rng.random() < 0.7 else "round", -1100, place.NOW)
        elif tiergarten.contains(at) and shape.area > 50_000:
            # The Tiergarten, a park from about 1740. Berliners cut it for firewood in the winters after 1945, and it was
            # planted again from 1949.
            for x, y in scatter(shape, int(shape.area / dense), rng):
                add(x, y, rng.uniform(10, 20), "round", 1740 + int(rng.integers(0, 40)), 1946)
                add(x, y, rng.uniform(9, 18), "round", 1950 + int(rng.integers(0, 20)), place.NOW)
        else:
            young.append((shape, dense))
    trees.parks(young, {"round": 0.85, "pine": 0.15})
    trees.avenues(avenues)
    trees.country(5000, {"round": 0.6, "pine": 0.4})
    return trees.all()


SHARED: dict = {}


def _today() -> tuple[list, list]:
    found = modern.houses(SHARED["features"], SHARED["taken"], SHARED["data_dir"], SHARED["inside"], SHARED["east"])
    return found, modern.buildings(found)


def _part(name: str) -> object:
    s = SHARED
    if name == "window":
        return fabric.in_window(s["maps"], s["geography"]["cores"], s["walled"], s["wet"])
    if name == "1945":
        return fabric.of_1945(s["maps"], s["found"], s["wet"])
    if name == "tenements":
        return fabric.tenements(modern.Blocks.read(s["data_dir"]), s["ring"], s["drawn"], s["found"], s["wet"])
    if name == "towns":
        return fabric.towns(s["geography"]["towns"], s["features"], s["wet"])
    if name == "villages":
        return fabric.villages(s["geography"]["villages"], s["features"], s["wet"])
    return fabric.early(s["geography"].get("early", []), s["wet"])


STEPS = {"city": berlin}
