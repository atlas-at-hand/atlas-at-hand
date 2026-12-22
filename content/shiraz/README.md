# Shiraz

The city of Shiraz: `uv run atlas derive shiraz` (two and a half minutes), after fetching `openstreetmap-iran-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`.

The middle of the square lies between Karim Khan's citadel and the tomb of Hafez, so that the old city, the gorge with the Quran Gate and Eram Garden lie on the finer ground. Qasr-e Abu Nasr, Barm-e Delak, the airport and the gardens of Qasr al-Dasht are on the rest. The lake of Maharlu lies beyond it, and so does the dam of Band-e Amir.

`geography.yaml` has the watered `valley`, the rivers and the stream of Rokn al-Dawla (`river`), the walls of Qasr-e Abu Nasr, three city walls on one line with gaps at the six gates, the `towns` with how full each was in each year, the bazaars that fill first (`spines`), the directions of the lots (`turns`), the `pools` of the quarters, and the villages of the plain. The ring of the wall follows the streets around the old city.

OpenStreetMap has nearly every house of the old city and few elsewhere. `derivations/shiraz/modern.py` keeps the mapped ones and lays out the rest by Isfahan's rules (`isfahan/modern.py`), but adds none in a hectare that is mapped well. Satellites saw nearly twice as much built ground in 1975 as the people of that year fit, so the number of houses in each year follows the censuses (`GROWTH`). The houses before ours, the pools, the ruins, the villages and the orchards follow Samarkand's rules (`samarkand/fabric.py` and `trees.py`), and the rivers Damascus' (`damascus/river.py`).

The shapes made for Shiraz are in `web/src/city/shiraz.ts`: shrines under a dome like a pear (`gonbad`), the pavilion of Hafez (`hafezieh`), the house for the Quran (`khoda`), mansions with a porch under a tiled crest (`emarat`), the Quran Gate (`taq`) and the tomb of Saadi (`saadieh`). Mosques, schools, houses and baths are Isfahan's `iwan`, the citadel is Herat's `arg`, and the city gates are Bukhara's `darvoza`.

Many years of small mosques, baths and houses are estimates, and their texts say so. The Persian articles about them give only the dynasty.
