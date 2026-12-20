"""Derivations: turn fetched source files into atlas products.

Each derivation reads originals from the raw store, and writes grids for the map,
rasters for the inspector and product metadata to <data>/web/<release>/.
The per-reconstruction steps live in atlas.derivations.
"""

from importlib import import_module

from atlas.derivations import (
    gapslip,
    hibbert,
    ice7g,
    landscape,
    paleomist,
    roman_roads,
    sea_ice,
    world_at_war,
)
from atlas.derivations.city import place
from atlas.importers import beyer, ice7g_na, sea_ice_index
from atlas.importers import gapslip as gapslip_importer
from atlas.importers import hibbert2018
from atlas.importers import itinere
from atlas.importers import paleomist as paleomist_importer
from atlas.importers import world_at_war as world_at_war_importer

DERIVATIONS = {
    ice7g_na.SOURCE_ID: ice7g.STEPS,
    paleomist_importer.SOURCE_ID: paleomist.STEPS,
    gapslip_importer.SOURCE_ID: gapslip.STEPS,
    hibbert2018.SOURCE_ID: hibbert.STEPS,
    itinere.SOURCE_ID: roman_roads.STEPS,
    sea_ice_index.SOURCE_ID: sea_ice.STEPS,
    beyer.SOURCE_ID: landscape.STEPS,
    world_at_war_importer.SOURCE_ID: world_at_war.STEPS,
    # Each city is a package of its own, named by its id.
    **{city.id: import_module(f"atlas.derivations.{city.id}").STEPS for city in place.CITIES},
}
