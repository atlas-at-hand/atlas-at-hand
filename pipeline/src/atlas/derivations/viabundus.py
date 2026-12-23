"""The roads of northern Europe from Viabundus, as files for the map in the format of atlas.derivations.roman_roads.

The source has the roads of 1350 to 1650. Its documentation says that the network "had developed naturally and largely
remained constant over centuries" until it changed quickly from the end of the 17th century, and that sources before 1350 are
too scarce to draw it from. So a road without a start shows from FOUNDED, when most towns of the region were founded, and one
without an end until modern roads took its place. The step `use` finds out from today's roads which of them are still
followed (2 minutes), and `roads` puts the years of content/roads/end_of_use.yaml to that.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from atlas.catalogue import LegendEntry, Uncertainty, VectorSet, build_catalogue, write_vectors
from atlas.derivations import road_use
from atlas.derivations.road_files import Road, write_roads
from atlas.derivations.roman_roads import middle
from atlas.fetch import SourceLock, raw_path
from atlas.importers import viabundus
from atlas.importers.itinere import Segment
from atlas.sources import SourceRecord, publication_blockers

ROAD_COLOUR = "#7b3f6b"
ATTRIBUTION = "Viabundus 2.1, Holterman et al. (CC BY 4.0), changed; last years estimated with GRIP4 (Meijer et al.)"

FOUNDED = 1200
SOURCE_START, SOURCE_END = 1350, 1650

METHOD = (
    "The land roads of Viabundus, drawn by its authors from regional studies, old maps and sources of the years 1350 to 1650. "
    "Ferries, rivers, canals and sea routes are left out, and the lines are simplified to within about 80 metres. Its "
    "documentation says that the network changed little over the centuries before the end of the 17th. The atlas therefore shows "
    f"a road without a start from {FOUNDED}, when most towns of the region were founded, and one without an end until modern "
    "roads were built in that region. The larger the road of today that follows it (GRIP4), the earlier that is, and "
    "a road that none follows goes first. Both are estimates of the atlas, and the years of each region are partly guesses."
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


def dated(segment: Segment, found: road_use.Use, region: road_use.Region) -> Road:
    first = FOUNDED if segment.start is None else segment.start
    if segment.end is not None:
        return Road(segment, min(first, segment.end), segment.end)
    begin, end = region.replaced
    kept = found.today >= road_use.HALF
    part = (found.kind - 1) / (road_use.LOWEST - 1) if kept else 0
    return Road(segment, first, max(round((begin + part * (end - begin)) / 10) * 10, SOURCE_END, first), kept)


def roads(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[VectorSet]:
    root = data_dir / "web" / release
    segments = _segments(lock, data_dir)
    uses, regions = road_use.load(_use_file(data_dir)), road_use.regions()
    if unknown := {uses[segment.id].country for segment in segments} - regions.keys():
        raise ValueError(f"content/roads/end_of_use.yaml has no region for the countries {sorted(unknown)}")
    kept = [dated(segment, uses[segment.id], regions[uses[segment.id].country]) for segment in segments]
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
