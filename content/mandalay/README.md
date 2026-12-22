# Mandalay

The royal cities around Mandalay: `uv run atlas derive mandalay` (3 minutes), after fetching `openstreetmap-myanmar-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. Today's houses come from OpenStreetMap, which has more of them here than Overture.

The middle of the square lies between Mandalay and Amarapura, so that Ava, Sagaing with its hills, Kaunghmudaw and Mingun are all inside it. Kings moved the capital between these places, with its people and often with its houses, within a year or two.

`content/mandalay/geography.yaml` has the walls and moats, the `towns` with how full each was in each year (`inside` gives a town the ground of a wall), the fires, the `waters` that came (`dry` before) and went (`wet`), the villages, streets and bridges. Mandalay's city wall is in 16 pieces, with openings at its 12 gates. The pavilions over the gates and bastions are four landmarks, one for each side.

Mandalay builds as Hanoi and Huế do (`content/hue/README.md`): `hanoi/fabric.py` lays out the towns, `hue/water.py` makes the waters of each age and `hue/plain.py` the low ground of the rice. Its towns take `slack: 1`, so that a new capital fills in the years its levels name. The blocks of old Mandalay lie between today's streets, which keep the grid of 1857. In `derivations/mandalay/`, `houses.py` has the houses of teak and bamboo and the barracks, `water.py` finds today's rivers and lakes, and `__init__.py` puts it all together.

The shapes made for Mandalay are in `web/src/city/mandalay.ts`: halls and gates under tiered spires (`pyatthat`, `turrets`), the fields of small stupas with the marble slabs (`stelae`), U Bein's bridge (`teak`), the pagodas of Kaunghmudaw, Hsinbyume and Mingun (`kaunghmu`, `meru`, `pahto`) and the pairs of lions (`chinthe`).
