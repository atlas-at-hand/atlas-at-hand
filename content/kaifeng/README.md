# Kaifeng

The city of Kaifeng, with Daliang of the Wei, the Northern Song capital and the cities that the Yellow River buried: `uv run atlas derive kaifeng` (about 4.5 minutes), after fetching `openstreetmap-henan-2026`, `overture-kaifeng-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. It starts in 750 BCE, so its codes for old years have steps of 10 years (`OLD_YEARS`), and the old cover holds everything before the flood of 1642.

The middle lies in the north of the Qing walled city, between the Dragon Pavilion and Xiangguo Si, so that the walled city lies on the finer ground, and the outer wall of the Song, the Po Pagoda and the Yellow River on its dikes 10 to 13 km to the north on the rest.

`content/kaifeng/geography.yaml` has:

- `waters`: the Yellow River from about 1400, the Hong Gou of the Wei, the Bian, the Cai, the Wuzhang and the Jinshui canals of the Song (lines with a width), the Jinming Pool, the moat of the outer city, the lakes of today with the years they came, and the floods of 225 BCE, 1642 and 1841 (`flood`), each for one year. `silt` marks the water that the map draws brown, and `willows` the canals lined with trees.
- `ancient`: the quarters before the flood of 1642, each with its share of built lots by year: the town of Yi, Daliang, the county town of Junyi, the palace, Xiangguo Si, Kaibao Si, the markets by the Zhou Bridge, the inner city, the Jin additions and the outer city, and the suburbs of Daliang, Bianzhou, the Song capital and the Ming city along the roads out of their gates and along the Bian, and all round the Song outer wall. A quarter's `heart`, `streets` or `road` are what its houses crowd along, and they thin out over its `reach` (`fabric.ranked`).
- `towns`: the Qing walled city of 1662 and its suburbs, whose lanes are today's.
- `villages`, `later` (the ground with houses by 1912, 1949, 1962 and 1980), `squares`, `gardens`, `halls`, `walls`, `bridges`, `streets` and the names on the map (`quarters`).

In `pipeline/src/atlas/derivations/kaifeng/`:

- `waters.py` makes the water of each age from `waters`, with a picture before each change, and marks the floods' pictures, which houses do not keep out of.
- `fabric.py` lays out the houses before ours with Xi'an's houses (`xian/fabric.py`), ending each city with the flood or the sack that ended it, and the farms of the country.
- `modern.py` gives today's outlines from Overture their years and looks, as Xi'an's does. More low houses of the lanes stand from before 1949 than in Xi'an, most of them built after the flood of 1841.
- `trees.py` plants the parks, the avenues, the willows along the canals, the gardens, the yards and the groves of the country, and lets each tree live on one side of a flood.
- `__init__.py` joins it all. Where satellites see more built ground than Overture's outlines hold, `xian/gaps.py` adds houses.

`web/src/city/grounds/kaifeng.ts` holds the fields, the bare silt after each flood and the paving through time.
