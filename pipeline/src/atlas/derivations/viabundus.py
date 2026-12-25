"""The roads of northern Europe from Viabundus, as files for the map in the format of atlas.derivations.roman_roads.

The source has the roads of 1350 to 1650. Its documentation says that the network "had developed naturally and largely
remained constant over centuries" until it changed quickly from the end of the 17th century, and that sources before 1350 are
too scarce to draw it from. So the year of a road without a start is an estimate (`begun`): the ways between two places
begin once a source mentions both, and the roads beside them follow, all of them by SOURCE_START. A road without an end
shows to this day where a road of today follows it, and otherwise until the old network was given up. The step `use` finds
out which are followed (2 minutes), and `roads` puts the years of content/roads/end_of_use.yaml to that.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from atlas.catalogue import LegendEntry, Uncertainty, VectorSet, build_catalogue, write_vectors
from atlas.derivations import road_use
from atlas.derivations.road_files import STILL, Road, lengths, write_roads
from atlas.derivations.road_network import ends, grown, routes
from atlas.derivations.roman_roads import middle
from atlas.fetch import SourceLock, raw_path
from atlas.importers import viabundus
from atlas.importers.itinere import Segment
from atlas.sources import SourceRecord, publication_blockers

ROAD_COLOUR = "#7b3f6b"
ATTRIBUTION = "Viabundus 2.1, Holterman et al. (CC BY 4.0), changed; last years estimated with GRIP4 (Meijer et al.)"

SOURCE_START, SOURCE_END = 1350, 1650
# Few places have a mention from before this year. Where they do, the roads are the Roman ones.
EARLIEST = 700
# Kilometres within which a settlement belongs to a crossing of the roads, and how much longer a secondary road counts.
TO_ROAD_KM, BYWAY = 1.0, 1.4

METHOD = (
    "The land roads of Viabundus, drawn by its authors from regional studies, old maps and sources of the years 1350 to 1650. "
    "Ferries, rivers, canals and sea routes are left out, and the lines are simplified to within about 80 metres. Its "
    "documentation says that the network changed little over the centuries before the end of the 17th. The atlas therefore "
    "estimates when a road without a start began: the shortest ways between neighbouring places once a source mentions both of them, "
    f"and the other roads after those they lead to, all by {SOURCE_START}. It shows a road without an end to this day where a road of "
    "today follows it (GRIP4). Where none does, it shows until modern roads were built in that region. "
    "Both are estimates, and the years of each region are partly guesses."
)
UNCERTAINTY = (
    "Certain roads lie on the line. Conjectured ones lie more or less there. Hypothetical ones are uncertain, or "
    "copied roughly from an older map of the Hanseatic trade roads. Years outside 1350 to 1650 may be wrong by a century or more."
)


def _segments(lock: SourceLock, data_dir: Path) -> list[Segment]:
    return viabundus.read_segments(raw_path(data_dir, lock.get(viabundus.FILE).sha256))


def _use_file(data_dir: Path) -> Path:
    return data_dir / "derived" / viabundus.SOURCE_ID / "use.json"


def use(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[VectorSet]:
    road_use.save(road_use.use(_segments(lock, data_dir), data_dir), _use_file(data_dir))
    return []


def within(years: np.ndarray) -> np.ndarray:
    """How many years a mention may lie after the one given. For "the 12th century" the source writes 1100."""
    return np.select([years % 100 == 0, years % 50 == 0, years % 25 == 0], [100, 50, 25], 0)


def begun(segments: list[Segment], settlements: list[tuple[float, float, int]]) -> np.ndarray:
    """The year in which each road without a start probably began."""
    lines = [np.array(segment.line) for segment in segments]
    joints, places = ends(lines)
    at, mentioned = np.array([s[:2] for s in settlements]), np.array([s[2] for s in settlements])
    first = (mentioned + within(mentioned) * road_use.chance(at)).clip(EARLIEST, SOURCE_START)
    first = np.where(first == EARLIEST, EARLIEST + 100 * road_use.chance(at), first)
    away, crossing = cKDTree(road_use.sphere(places)).query(road_use.sphere(at))
    order = np.lexsort((first, crossing))
    order = order[away[order] < TO_ROAD_KM * 1000]
    towns, which = np.unique(crossing[order], return_index=True)
    years = first[order][which]
    km = np.array([lengths(line)[-1] for line in lines])
    main = np.array([segment.type == "Main Road" for segment in segments])
    ways, opened = routes(joints, len(places), km * np.where(main, 1, BYWAY), towns, years, places)
    # A road beside those ways is as old as the younger of the places nearest to its two ends.
    nearest = years[cKDTree(road_use.sphere(places[towns])).query(road_use.sphere(places))[1]]
    out = nearest[joints].max(axis=1).astype(float)
    inside = np.zeros(len(segments), bool)
    for way, year in zip(ways, opened):
        out[way] = np.where(inside[way], np.minimum(out[way], year), year)
        inside[way] = True
    known = np.array([segment.start is not None for segment in segments])
    out[known] = [segment.start for segment in segments if segment.start is not None]
    latest = SOURCE_START - 50 * road_use.chance(np.array([line[len(line) // 2] for line in lines]))
    return np.minimum(grown(joints, len(places), out, inside, known), np.where(known, out, latest)).astype(int)


def dated(segment: Segment, begun: int, found: road_use.Use, region: road_use.Region) -> Road:
    """The road with its years. `begun` is when it probably began."""
    first = begun if segment.start is None else segment.start
    if segment.end is not None:
        return Road(segment, min(first, segment.end), segment.end)
    off = float(road_use.drift(np.array(middle(segment.line)))[0])
    if found.today >= road_use.HALF:
        return Road(segment, first, STILL, road_use.taken_over(found, region, first, off))
    begin, end = region.replaced
    year = round(begin + found.today / road_use.HALF * (end - begin) + off * road_use.DRIFT)
    return Road(segment, first, max(year, SOURCE_END, first))


def roads(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[VectorSet]:
    root = data_dir / "web" / release
    segments = _segments(lock, data_dir)
    uses, regions = road_use.load(_use_file(data_dir)), road_use.regions()
    if unknown := {uses[segment.id].country for segment in segments} - regions.keys():
        raise ValueError(f"content/roads/end_of_use.yaml has no region for the countries {sorted(unknown)}")
    settlements = viabundus.read_settlements(raw_path(data_dir, lock.get(viabundus.NODES).sha256))
    kept = [dated(segment, year, uses[segment.id], regions[uses[segment.id].country])
            for segment, year in zip(segments, begun(segments, settlements).tolist())]
    places = {segment.id: np.array(middle(segment.line)) for segment in segments}
    first_year, last_year = write_roads(record.id, kept, places, root)
    product = VectorSet(
        id=f"{record.id}-roads", layer="roads", title="Viabundus", source_id=record.id, evidence_class="derived_estimate",
        method=METHOD, uncertainty=Uncertainty(state="qualitative", text=UNCERTAINTY), attribution=ATTRIBUTION,
        citation=str(record.citation), publishable=not publication_blockers(record), first_year=first_year, last_year=last_year,
        legend=(LegendEntry(label="Road of the Middle Ages and early modern times", colour=ROAD_COLOUR),), index=f"{record.id}/index.json",
    )
    write_vectors(root, product)
    build_catalogue(root)
    print(f"{len(kept)} roads, from {first_year} to {last_year}")
    return [product]


STEPS = {"use": use, "roads": roads}
