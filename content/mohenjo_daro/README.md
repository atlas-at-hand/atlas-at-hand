# Mohenjo-daro

The city of the Indus Civilisation at Mohenjo-daro in Sindh, Pakistan, from the village before the city about 2800 BCE to the ruins and villages of today: `uv run atlas derive mohenjo_daro`, after fetching `openstreetmap-pakistan-2026`, `overture-mohenjo-daro-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. OpenStreetMap has 39 of today's houses, so they come from Overture.

`content/mohenjo_daro/geography.yaml` has the `waters` (the courses of the Indus in each age, all guesses, and today's river and canals before they were there), the foot of the citadel and the banks against floods, the streets, the `towns` with the share of each quarter that was built on, the `excavated` areas with the year of their digging, the villages of each age, and the `site`, inside which nobody lives today. `landmarks.yaml` draws the buildings with the kinds `harappan`, `khuhi` (a well whose shaft stands free, also a round kiln) and `thul` (the stupa), all in `web/src/city/mohenjo.ts`.

In `derivations/mohenjo_daro/`, `fabric.py` cuts each quarter along the compass into blocks and houses, builds them anew after the floods, turns the last ones into heaps and sets their walls free from the year the excavators came. It also lays out the villages. `river.py` makes today's river and canals and keeps the mounds as high as satellites measured them. `modern.py` gives today's houses their years and looks, and `trees.py` plants the woods along each course of the river.

## Sources

- John Marshall (ed.), *Mohenjo-daro and the Indus Civilization* (1931), volume 1, and Ernest Mackay, *Further Excavations at Mohenjo-daro* (1938), volume 1, both read as text on archive.org. The names of houses, blocks and streets, their sizes, what was found in them and the layers they belong to are theirs. Nothing was traced from their plans.
- Michael Jansen and others' interim reports on the surveys of the 1980s, for the area of the mounds and the year of Moneer's dig.
- Wikipedia in English, German, French, Spanish and Italian for dates, the numbers of people, the digs since 1945, the airport, the college and the floods.

## Not checked or estimated

- The excavators dated by layers. The years given to them here (Intermediate III about 2400 to 2350 BCE, Intermediate II and I to 2150, Late III to 2100, Late II to 2000, Late I to 1850) are estimates, and so are the years of the two great floods.
- Twelve houses and other small buildings of HR and VS have no period in the reports, and their `built` says so.
- What Wheeler and Dales thought is from Wikipedia. Their own reports were not read, nor the plans and plates of Marshall and Mackay.
- The places of buildings inside the dug areas are read from descriptions and can be wrong by 10 to 40 metres. The gates, the towers, the small fort and the wall by Central Street are guesses in shape and size.
- All quarters outside the dug areas, the second and third long street, the suburbs, the courses of the river before today's and every village before about 1900.
- The years of the museum, the statue at the entrance, the railway stations and the banks against floods.
- The ground is today's in every age. In the city's time the plain lay about seven metres lower.
