# Backlog

Everything that is wanted and not yet done, the most important first. `docs/plan-stories-cities-routes.md` holds the reasons and the way of working, and `docs/spec.md` what each layer must be able to say. Add a line here for every new wish, and delete it once it is on atlasathand.com.

Priority 1 is being worked on or comes next, 2 comes after it, 3 has its turn after those, and 4 is far off. The owner chose cities, routes, battles and events, in that order, and added the others later. Where an item's place is a suggestion that the owner has not confirmed, it says so.

## Priority 1: now

- [ ] **Put the source files online,** free on GitHub, so that nothing depends on one computer. The plan is `docs/plan-source-storage.md`, and the owner starts it on the other computer. The irreplaceable files come first.

## Priority 2: the content

1. [ ] **The 500 most iconic cities,** each with its history. 120 exist. First step: a list of 500 for the owner to approve.
2. [ ] **All trade routes and roads in history.** The Roman roads, Viabundus (northern Europe) and the great trade routes are there. The highways, primary and secondary roads of today are there too (GRIP4), with a year for each that is mostly an estimate. Before them, and where no source has roads, dashes show ways that people probably took, along the lines of later roads (`derivations/old_ways.py`). Missing: sources for the old roads of the rest of the world in place of those estimates, such as Finland's historical roads (Zenodo 8335931, CC BY 4.0), roads that were given up in modern times, railways, sources for the years in `content/roads/end_of_use.yaml` and `content/roads/built.yaml`, many of which are guesses, and sources for the goods of many routes. Look at the note on Gulf oil at each release, since it speaks of the Strait of Hormuz as it is in December 2026. Roads of today still in loose bits: Colombia, Indonesia and the Philippines, where GRIP4 has gaps wider than the 3 km that the atlas joins by itself. Data that would replace guesses: the French roads of the 18th century on Cassini's map (Perret, Gribaudi and Barthelemy 2015, doi:10.7910/DVN/28674, CC0), Galicia in the middle of the 19th century (Mendeley Data j9mvw2zwgf). CHRONEX-US is not one of them: its years are estimates of a model. **The rule since 2026-12-25 is historic accuracy: a road shows only where and when a source supports it.** `reports/Historic roads of the world.md` says which sources there are, what the map should stop drawing and what it can draw instead, and `research_notes/Historic roads of the world/` holds the roads with their sources. Mats decides on it before the map changes. Al-Ṯurayyā for the Islamic world and Michelin's maps of Africa need their licences cleared first. *Suggested next:* a route in the link, so that it can be shared.
3. [ ] **Every battle, siege and sea battle as its own sequence,** like Lützen and Waterloo. World at War lists 5,617, and 15 have a site of their own. The way of writing them (`content/happenings/`), the player and those 15 are done, on the ground of their day. Next: rough drafts of the best-known others. Left from the 15: what their sites tell of single hills, farms and roads when one points at them, and 3D Vienna during its battle of 1683, which now shows the drawn ground.
4. [ ] **Events,** a new category played out like a battle: the Ides of March, the Peasants' Revolt, the flight of the French king and queen, Jack the Ripper, Pompeii and more. Done, and checked against their sources: the Ides of March, the eruption of Vesuvius, the Peasants' Revolt, the flight to Varennes and the Whitechapel murders.
5. [ ] **Human groups and migrations from 20,000 BCE.** A first draft is there, 356 groups and 101 migrations compared with their sources, with inferred migrations drawn unlike written ones. Missing: sources better than an encyclopedia for many of them, a check by people who know each region, more groups where the map is bare, and finding a group through the search. *Suggested place.*
6. [ ] **Rivers and other physical geography as they changed over the millennia.** The Nile delta is done from 20,000 BCE to today (`content/shores/`), and other deltas can follow the same way: Mesopotamia, the Indus, the Yellow River, the Ganges, the Po, the Rhine, the Danube and the Mississippi. Elsewhere rivers begin in 3000 BCE, nearly all on their modern courses. The map should show older courses, deltas that grew, lakes that came and went, such as those dammed by ice, and rivers on land that the sea has since covered. Coasts, ice, the green Sahara, dams and some shrunken lakes change already. *Suggested place.*

7. [ ] **Explorations through world history,** the biggest first, and then the lesser known. Each shows the route as it went on, its ships and people, where it stopped and what it met. Done, and checked against their sources: Columbus in 1492, Magellan and Elcano, Zheng He's last voyage and Vasco da Gama. *Suggested place, and suggested order of the others:*
   - The biggest: Cook, Marco Polo, Lewis and Clark, Amundsen and Scott.
   - Lesser known: Hanno along Africa, Pytheas to the north, Zhang Qian to the west, Faxian and Xuanzang to India, the Norse to Vinland, Ibn Battuta, the Polynesian voyages, Bering, Barth in the Sahara, Nain Singh in Tibet.

- [ ] **Overgrown ruins drawn whole.** 18 landmarks with the look `grass` look like the whole building, such as `thermae-maiores` in Budapest, `caliphal-baths` in Córdoba, `quay` in Thebes and `nam-giao` in Hue. `Remains` in `web/src/city/ruins.ts` could leave a low mound. *Suggested place.*
- [ ] **Islands in the inspector.** The ice model has no land on islands as small as Cuba, Sri Lanka or Timor, so a click there may say that it is sea. The map itself draws them. *Suggested place.*
- [ ] **Credits that cover the map.** On a computer the credits stand open over the lower third of the map near a city, and over more than half of it in the compare view in a small window. On a phone they fold into a button. *Suggested place.*
- [ ] **Harbours before they were dug.** `derivations/budapest/waters.py` widens all of today's water in early years, which may show harbours that were dug later. Cologne had the same fault and was put right in its own code. Look at Budapest before the 1870s first. *Suggested place.*
- [ ] **Real years for Seville's houses.** Its houses of today have estimated years, because the Spanish cadastre's services gave no answers in December 2026. `importers/catastro.py` reads its files for Madrid, and `houses` in `derivations/seville/modern.py` could take the years from them. *Suggested place.*
- [ ] **Palaces without a court have a hole in the roof.** `palace` in `web/src/city/landmarks.ts` divides by `courts`, so `courts: 0` leaves the middle open. Landmarks in Cahokia, Cologne, Granada, Milan and Tokyo have it. *Suggested place.*
- [ ] **Better heights for Cologne.** North Rhine-Westphalia's and the city's models of buildings and ground are open under "Datenlizenz Deutschland – Zero – Version 2.0", the licence of Berlin's data. They would give real heights and roofs, and finer ground. *Suggested place.*

## Priority 3: open to everyone

- [ ] **A draft mark** on content that nobody has checked, with a link to correct it.
- [ ] **Corrections with a source:** a form from the map, previews for pull requests from outside, a guide to running the site, and reviewers for regions.
- [ ] **Editing directly in the app.** Every change needs a source, and its reason and source are kept with it.
- [ ] **No patches missing in the roads and streets of cities.** Go through the cities that exist and estimate what is missing, and show each street for as long as it was used. The rule holds for new cities already. London is done: `derivations/london/streets.py` fills blocks that lost their streets, and `whole=True` in `today.ways` keeps a road whole from end to end and leaves out short openings between two tunnels. The other cities still have roads whose parts begin in different years. *Suggested next:* turn `whole` on for all of them, which needs each to be derived again.
- [ ] **A call for contributors,** once the above works.
- [ ] **More free storage** before paying: Zenodo or GitHub for old releases, and an application to Cloudflare's Project Alexandria.

## Priority 4: the end goal

- [ ] **Every editor argues the case for a change with a language model,** long after everything else here.
