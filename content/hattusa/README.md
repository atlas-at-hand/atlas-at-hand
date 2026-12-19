# Hattusa

The Hittite capital at Boğazkale in Turkey, from the first farmers on Büyükkaya about 5500 BCE to the open-air site today: `uv run atlas derive hattusa`, after fetching `openstreetmap-turkey-2026`, `overture-hattusa-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`.

`content/hattusa/geography.yaml` has the ponds of the Upper City with the years they held water, the city walls in three states (standing until the fire of about 1180 BCE, a grassy mound after it, and footings of grey stone from the year the excavators cleared them), the wall rebuilt in 2003 to 2005, the rampart of Yerkapı, the settlements of each age with the share of their land built on, the areas the excavators cleared, the village of Boğazköy and the streets between the gates. `landmarks.yaml` draws the temples, palaces, storerooms and gates with the kind `hittite` (`web/src/city/hattusa.ts`), whose looks are `whole`, `ruin` for what the fire left, `grass` for the mound and `floor` for the excavated footings, and the rocks of the site with `rock`.

In `derivations/hattusa/`, `fabric.py` lays out the houses of every age before ours, keeps them off steep ground and away from the edges of their quarters until those are full, turns the houses that stood when Anitta burned the town about 1700 BCE and when the city burned about 1180 BCE into heaps of burned brick, and gives the houses of the excavated areas footings of stone from the year of the digging. It also puts an earlier village house before many of today's. `modern.py` takes today's houses from Overture and their years from GHSL, and `trees.py` plants the oak groups of the hills, cut while the city stood, and the poplars and fruit trees of the village.

## Sources

- The walls follow Klaus-Peter Simon's plans of Hattusa in four phases on Wikimedia Commons (CC BY-SA 3.0, after Schachner 2011), traced from the pictures and set on the ground by Büyükkale, Yerkapı and the gates that OpenStreetMap maps. The buildings of Büyükkale are placed after Simon's plan of the citadel (CC BY-SA 3.0, after Seeher 2002) on the footings that OpenStreetMap maps.
- The places of most temples, gates and buildings are those of OpenStreetMap's footings. The numbers of Temples 2, 3, 4, 5, 7, 30 and 31 come from the site's own sign of 2004, photographed on Wikimedia Commons ("Hattuşa Upper city plan in 2004 3553.jpg").
- Sizes and dates come from English and German Wikipedia (Hattusa, Büyükkale, Großer Tempel von Ḫattuša, Kesikkaya, Kızlarkayası, Nişantaş, Yazılıkaya), the pages of Turkish Archaeological News, which quote the German Archaeological Institute's signs, Seeher and others' Büyükkaya II (2021), Diffey and others (Antiquity 2020) on the silo, and Schachner and Krüger on the northern Lower City.
- The DAI's own publications are free to read but not openly licensed, so nothing was traced from them. The plan sheets of Schachner's BoHa 30 in iDAI.repo are CC BY 4.0 and could give the Lower City's houses more exactly later.

## Not checked or estimated

- The sizes of most temples of the Upper City are those of the mapped footings. The temple quarter's temples are drawn without their numbers, which the sources online do not give.
- The places of the Roman camp, the square houses, the house of the chief of the guards, the grain pits of Büyükkaya and the second East Pond are estimates; the second East Pond is not drawn.
- When each stretch of wall and each quarter was dug is an estimate from the years its excavator worked there, unless the texts name a year.
- When Boğazköy was renamed Boğazkale is given as 1936 by Turkish Wikipedia only.
