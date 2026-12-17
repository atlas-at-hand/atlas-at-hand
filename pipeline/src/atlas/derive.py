"""Derivations: turn fetched source files into atlas products.

Each derivation reads originals from the raw store, and writes grids for the map,
rasters for the inspector and product metadata to <data>/web/<release>/.
The per-reconstruction steps live in atlas.derivations.
"""

from atlas.derivations import (
    amsterdam,
    athens,
    baghdad,
    beijing,
    cairo,
    constantinople,
    cusco,
    damascus,
    delhi,
    fez,
    gapslip,
    hanoi,
    hibbert,
    ice7g,
    isfahan,
    kyoto,
    landscape,
    lisbon,
    london,
    mexico_city,
    moscow,
    nara,
    paleomist,
    paris,
    rome,
    sea_ice,
    seoul,
    st_petersburg,
    stockholm,
    vienna,
    tokyo,
    world_at_war,
    xian,
)
from atlas.importers import beyer, ice7g_na, sea_ice_index
from atlas.importers import gapslip as gapslip_importer
from atlas.importers import hibbert2018
from atlas.importers import paleomist as paleomist_importer
from atlas.importers import world_at_war as world_at_war_importer

DERIVATIONS = {
    ice7g_na.SOURCE_ID: ice7g.STEPS,
    paleomist_importer.SOURCE_ID: paleomist.STEPS,
    gapslip_importer.SOURCE_ID: gapslip.STEPS,
    hibbert2018.SOURCE_ID: hibbert.STEPS,
    sea_ice_index.SOURCE_ID: sea_ice.STEPS,
    beyer.SOURCE_ID: landscape.STEPS,
    world_at_war_importer.SOURCE_ID: world_at_war.STEPS,
    "rome": rome.STEPS,
    "constantinople": constantinople.STEPS,
    "paris": paris.STEPS,
    "athens": athens.STEPS,
    "london": london.STEPS,
    "cairo": cairo.STEPS,
    "baghdad": baghdad.STEPS,
    "beijing": beijing.STEPS,
    "mexico_city": mexico_city.STEPS,
    "delhi": delhi.STEPS,
    "moscow": moscow.STEPS,
    "xian": xian.STEPS,
    "vienna": vienna.STEPS,
    "st_petersburg": st_petersburg.STEPS,
    "seoul": seoul.STEPS,
    "tokyo": tokyo.STEPS,
    "kyoto": kyoto.STEPS,
    "isfahan": isfahan.STEPS,
    "cusco": cusco.STEPS,
    "damascus": damascus.STEPS,
    "lisbon": lisbon.STEPS,
    "fez": fez.STEPS,
    "amsterdam": amsterdam.STEPS,
    "stockholm": stockholm.STEPS,
    "hanoi": hanoi.STEPS,
    "nara": nara.STEPS,
}
