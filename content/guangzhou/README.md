# Guangzhou

The city of Guangzhou, with Panyu of the Qin and the kingdom of Nanyue, the port of the Tang with its foreign quarter, the capital of the Southern Han, the three walled cities of the Song, the walled city of the Ming and the Qing, the Thirteen Factories and Shamian: `uv run atlas derive guangzhou` (4.5 minutes on the build machine with other cities being built beside it), after fetching `openstreetmap-guangdong-2026`, `overture-guangzhou-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. It starts in 250 BCE, so its codes for old years have steps of 7 years up to 1380 (`OLD_YEARS`, `LATER`). The middle lies between the old city and the river, so that Yuexiu Hill, the old port of Whampoa, the Canton Tower and Tianhe lie within the 13 km.

`content/guangzhou/geography.yaml` begins with `river`, both banks of the Pearl River's front channel in eleven years between 214 BCE and 1900. `waters` has the rocks and sandbanks of the river, Shamian, the moats, the lost lake Lanhu and the lakes dug in 1958, by Seoul's rules. `towns` are the quarters with the share of their lots that were built on in each year and the houses of each age. Villages, the outlines for the years of today's houses (`later`), walls in pieces that came down in different years, streets, squares, gardens, the streets with arcades, the rows of boats and the years of the bridges are there too.

In `derivations/guangzhou/`:

- `river.py` makes the river of each age from its banks. Between two years with a bank the river narrows evenly, and it is never narrower than today's.
- `fabric.py` makes the houses before ours: houses on posts, houses of earth, courts of grey brick, the narrow deep houses of the merchants' suburbs along today's lanes (`hanoi/fabric.py`), the rows of shops with arcades of the 1920s, and the boats of the river people along the banks of each age.
- `modern.py` takes today's buildings from Overture by Seoul's and Xi'an's rules. OpenStreetMap has few houses here. Where the satellites see more built ground than the outlines hold, `xian/gaps.py` lays out houses. Eight processes share this work.
- `trees.py` plants the hills, parks, gardens and avenues.
- `__init__.py` puts it all together. A house on ground that the river left begins after the river has left it (`dry`).

The reconstruction's sea covers some low land of the delta where no water was. `lowland` in the index keeps the city's own ground on it, also from high up.

Two landmark kinds are new, in `web/src/city/guangzhou.ts`: `canton` is the Canton Tower and `zhongshan` the Sun Yat-sen Memorial Hall. The other halls, gates, pagodas and towers use shapes of other cities.

Sources besides those above: the Guangzhou Daily of 9 March 2022, on the city's website, for the banks and widths of the river, and Chinese and English Wikipedia for the years and sizes of the landmarks, the walls, the factories and the numbers of people. The course of the walls before the Song, the river away from the old city, the villages and all ordinary houses before today are estimates.
