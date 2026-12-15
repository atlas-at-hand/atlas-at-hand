"""Derivations: turn fetched source files into atlas products.

Each derivation reads originals from the raw store, writes archival rasters to
<data>/derived/ and display assets plus product metadata to <data>/web/<release>/.
The per-reconstruction steps live in atlas.derivations.
"""

from atlas.derivations import gapslip, glac1d, ice6g
from atlas.importers import gapslip as gapslip_importer
from atlas.importers import glac1d as glac1d_importer
from atlas.importers import ice6g_c

DERIVATIONS = {
    ice6g_c.SOURCE_ID: ice6g.STEPS,
    glac1d_importer.SOURCE_ID: glac1d.STEPS,
    gapslip_importer.SOURCE_ID: gapslip.STEPS,
}

# Steps that run only when named with --step, because they replace the products of
# the steps above. `grids` writes the products the WebGL renderer draws.
OPTIONAL = {
    ice6g_c.SOURCE_ID: ice6g.OPTIONAL_STEPS,
    glac1d_importer.SOURCE_ID: glac1d.OPTIONAL_STEPS,
}
