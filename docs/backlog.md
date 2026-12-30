# Backlog

Everything that is wanted and not yet done, the most important first. `docs/plan-stories-cities-routes.md` holds the reasons and the way of working, and `docs/spec.md` what each layer must be able to say. Add a line here for every new wish, and delete it once it is on atlasathand.com.

Priority 1 is being worked on or comes next, 2 comes after it, 3 has its turn after those, and 4 is far off. The owner chose cities, routes, battles and events, in that order, and added the others later. Where an item's place is a suggestion that the owner has not confirmed, it says so.

## Priority 1: now

- [ ] **Put the source files online,** free on GitHub, so that nothing depends on one computer. The plan is `docs/plan-source-storage.md`, and the owner starts it on the other computer. The irreplaceable files come first.

## Priority 2: the content

1. [ ] **The 500 most iconic cities,** each with its history. 133 exist. First step: a list of 500 for the owner to approve. Tbilisi and Ani need heights from another source, since Copernicus publishes none at 30 m for Armenia and the land round it.
2. [ ] **All trade routes and roads in history.** The Roman roads, Viabundus (northern Europe) and the great trade routes are there. The highways, primary and secondary roads of today are there too (GRIP4), with a year for each that is mostly an estimate. Before them, and where no source has roads, dashes show ways that people probably took, along the lines of later roads (`derivations/old_ways.py`). Missing: sources for the old roads of the rest of the world in place of those estimates, such as Finland's historical roads (Zenodo 8335931, CC BY 4.0), roads that were given up in modern times, railways, sources for the years in `content/roads/end_of_use.yaml` and `content/roads/built.yaml`, many of which are guesses, and sources for the goods of many routes. Look at the note on Gulf oil at each release, since it speaks of the Strait of Hormuz as it is in December 2026. Roads of today still in loose bits: Colombia, Indonesia and the Philippines, where GRIP4 has gaps wider than the 3 km that the atlas joins by itself. Data that would replace guesses: the French roads of the 18th century on Cassini's map (Perret, Gribaudi and Barthelemy 2015, doi:10.7910/DVN/28674, CC0), Galicia in the middle of the 19th century (Mendeley Data j9mvw2zwgf). CHRONEX-US is not one of them: its years are estimates of a model. **The rule since 2026-12-25 is historic accuracy: a road shows only where and when a source supports it.** `reports/Historic roads of the world.md` says which sources there are, what the map should stop drawing and what it can draw instead, and `research_notes/Historic roads of the world/` holds the roads with their sources. Mats decides on it before the map changes. Al-Ṯurayyā for the Islamic world and Michelin's maps of Africa need their licences cleared first. *Suggested next:* a route in the link, so that it can be shared.
3. [ ] **Every battle, siege and sea battle as its own sequence,** like Lützen and Waterloo. World at War lists 5,617, and 15 have a site of their own. The way of writing them (`content/happenings/`), the player and those 15 are done, on the ground of their day. Twenty-seven more are done, with a ground written by hand in `content/battlefields/`: Thermopylae, Salamis, Gaugamela, Zama, Alesia, Pharsalus, Actium, the Teutoburg Forest, Hattin, Tours, Manzikert, Las Navas de Tolosa, Bouvines, Crécy, Grunwald, Blenheim, Leuthen, Saratoga, Panipat, Nagashino, Plassey, and as drafts the Red Cliffs, Ain Jalut, Lepanto, Myeongnyang, Austerlitz and Borodino. Next: rough drafts of the best-known others. Left from the 15: what their sites tell of single hills, farms and roads when one points at them, and 3D Vienna during its battle of 1683, which now shows the drawn ground.
4. [ ] **Events,** a new category played out like a battle: the Ides of March, the Peasants' Revolt, the flight of the French king and queen, Jack the Ripper, Pompeii and more. Done, and checked against their sources: the Ides of March, the eruption of Vesuvius, the Peasants' Revolt, the earthquake of Lisbon, the Boston Tea Party, the storming of the Bastille, the flight to Varennes, the eruption of Krakatoa, the Whitechapel murders, the assassination at Sarajevo, the October Revolution, the Kanto earthquake of 1923 and the fall of the Berlin Wall. Drafts, not yet checked: the fall of Constantinople, the Noche Triste, the Great Fire of London, the murder of Lincoln, the sinking of the Titanic, Gandhi's Salt March, the death of Socrates and the trial of Joan of Arc. The Kanto story still needs the accounts of Korean and Chinese survivors. Left in the player: a person who changes ships sets off too early when the ships are far apart (`personAt` in `web/src/happenings/happenings.ts`), motor cars carry the baggage sign, and a story's place names, such as "Town Hall", also show from far away.
5. [ ] **Human groups and migrations from 20,000 BCE.** A first draft is there, 356 groups and 101 migrations compared with their sources, with inferred migrations drawn unlike written ones. Missing: sources better than an encyclopedia for many of them, a check by people who know each region, more groups where the map is bare, and finding a group through the search. *Suggested place.*
6. [ ] **Rivers and other physical geography as they changed over the millennia.** The Nile delta, lower Mesopotamia with the head of the Persian Gulf, the delta of the Rhine with the Dutch coast, that of the Mississippi, that of the Po with the lagoons of the northern Adriatic, the Yellow River with the coasts of the Bohai and of Jiangsu, the Indus with the Rann of Kachchh, the mouth of the Guadalquivir with the Bay of Cádiz, and the Danube delta with the coast of Dobruja are done (`content/shores/`), and other deltas can follow the same way. Elsewhere rivers begin in 3000 BCE, nearly all on their modern courses. The map should show older courses, deltas that grew, lakes that came and went, such as those dammed by ice, and rivers on land that the sea has since covered. Coasts, ice, the green Sahara, dams and some shrunken lakes change already. *Suggested place.*

7. [ ] **Explorations through world history,** the biggest first, and then the lesser known. Each shows the route as it went on, its ships and people, where it stopped and what it met. Done, and checked against their sources: Columbus in 1492, Magellan and Elcano, Zheng He's last voyage, Vasco da Gama, Marco Polo, Ibn Battuta, Hanno, Pytheas, Zhang Qian, Faxian, Xuanzang, Nain Singh, Dias, Cabot, Cartier's three voyages, Mungo Park, Livingstone, Humboldt and Bonpland, Darwin on the Beagle, Burke and Wills, Przhevalsky's five journeys and Shackleton. Drafts, not yet checked in full: the Norse to Vinland, the settling of eastern Polynesia, Drake, Tasman, Bougainville with Jeanne Baret, Ibn Fadlan, Rabban Bar Sauma, William of Rubruck, Cook, Bering, Lewis and Clark, Barth, Cabeza de Vaca, Franklin, Amundsen's Gjøa, Amundsen and Scott. *Suggested place, and suggested order of the others:*

- [ ] **Overgrown ruins drawn whole.** 18 landmarks with the look `grass` look like the whole building, such as `thermae-maiores` in Budapest, `caliphal-baths` in Córdoba, `quay` in Thebes and `nam-giao` in Hue. `Remains` in `web/src/city/ruins.ts` could leave a low mound. *Suggested place.*
- [ ] **Islands in the inspector.** The ice model has no land on islands as small as Cuba, Sri Lanka or Timor, so a click there may say that it is sea. The map itself draws them. *Suggested place.*
- [ ] **Credits that cover the map.** On a computer the credits stand open over the lower third of the map near a city, and over more than half of it in the compare view in a small window. On a phone they fold into a button. *Suggested place.*
- [ ] **Harbours before they were dug.** `derivations/budapest/waters.py` widens all of today's water in early years, which may show harbours that were dug later. Cologne had the same fault and was put right in its own code. Look at Budapest before the 1870s first. *Suggested place.*
- [ ] **Borders and years that stories found wrong.** Serbia's border of 1914 lies too far north at Belgrade, so Semlin shows as Serbian. Cyprus in the 13th century is drawn as Nicaean and then Byzantine, but it was the Lusignan kingdom. Ireland shows as the United Kingdom until December 1922. Tokyo's fire of 1923 leaves out western Kanda, and the empty depot ground in Honjo has buildings in 1922. Ring roads of today show round Ahmedabad in 1930. The war gives 21 April 1526 for Panipat, but the battle's own story reckons 20 April from the weekday and the moon. Dengzhou and Xinyang show in Qi's colour when Yue Fei takes them in 1134, because the pieces of the map are coarse there. *Suggested place.*
- [ ] **More commanders of battles that are told:** McClellan, Custer, de Grasse, and those of the sieges of Jerusalem. *Suggested place.*
- [ ] **Two wars that commanders took part in and World at War lacks:** Tenshō-Jingo 1582 and Clive's attack on Gheria 1756. *Suggested place.*
- [ ] **Estimated birth years of commanders lose their "c."** The content says "c. -230" for Han Xin, and the panel shows "230-196 BCE". *Suggested place.*
- [ ] **Snow on the ground of a battle.** Stalingrad in January 1943 lies on green ground. *Suggested place.*
- [ ] **A fire disappears when its middle is off the screen,** in every happening that has one. Look at `web/src/happenings/actorLayer.ts`. *Suggested place.*
- [ ] **The yard and the lower rampart under the Ludwig wing in Prague.** The 3D palace closes them in, and the men of 1618 fell there. *Suggested place.*
- [ ] **Johann Ewald's diary, page 335,** on the people driven out of Yorktown in 1781. The story quotes it from a reader's comment. *Suggested place.*
- [ ] **Missing French and Swedish in the older wars,** among them the outcomes of the Mongol wars, Cyrus's conquests, Philip's wars and the Pyrrhic War. *Suggested place.*
- [ ] **Sea ice by season and year.** The map draws the ice that lasts through a summer of our time in every month and year, so Shackleton's and Franklin's ships lie in open water in winter. *Suggested place.*
- [ ] **Links from one story to the next,** as from Franklin to those who looked for the ships, or from the Tea Party to the war that followed. *Suggested place.*
- [ ] **Commanders that the battles name and World at War lacks:** Romanos IV and Muhammad al-Nasir. *Suggested place.*
- [ ] **Sugar cane as a cover for battle grounds.** The plain of Le Cap in 1791 is drawn as gardens. *Suggested place.*
- [ ] **Blackened ground after a fire.** The hills around Olympia lose their trees in 2007, but the ground stays green. *Suggested place.*
- [ ] **Olympia's village in the wars of the 20th century.** No source was found yet. *Suggested place.*
- [ ] **The border of Sind around 1000 crosses the flooded Rann of Kutch** in straight lines, now that `content/shores/indus-delta.yaml` shows the water there. *Suggested place.*
- [ ] **The Thermaic Gulf through time** in `content/shores/`. Beyond Thessaloniki's square the map draws today's delta as land in antiquity. *Suggested place.*
- [ ] **Check Torres's way through the strait against Hilder's book of 1980.** *Suggested place.*
- [ ] **A war for the southern Plains, 1867 to 1869** (Hancock's War, the Washita). *Suggested place.*
- [ ] **Move the grounds of Mohács and the Granicus** if the new digs and Körpe's survey settle where they were fought. *Suggested place.*
- [ ] **Draw floods and fires whose middle lies behind the camera.** They vanish when a reader moves close to the ground inside one. *Suggested place.*
- [ ] **States before 800 have no French or Swedish names** on World at War's own site. *Suggested place.*
- [ ] **The Mughal road from Lahore to Thatta** runs in a straight line over the hills south of Sehwan, and Keenjhar Lake is not drawn (`content/shores/indus-delta.yaml`). *Suggested place.*
- [ ] **More commanders of the Andes:** Huayna Capac, Manco Inca and Diego de Almagro. *Suggested place.*
- [ ] **Stockholm's quay in 1520:** a strip of today's street north-east of the castle already shows, partly in the water. *Suggested place.*
- [ ] **Steps for the Suez war of 1956,** where Eisenhower stopped his allies, and Lombok under its own ruler until 1894, since the map draws it with Bali. *Suggested place.*
- [ ] **French and Swedish for the older commanders.** 941 strings are missing in each language. *Suggested place.*
- [ ] **Check Samori's steps against Yves Person's work,** which was not read when they were written. *Suggested place.*
- [ ] **Wars of Oceania without steps,** ten of them, such as Whanganui in 1847, the Dog Tax War, Castle Hill and New Britain in 1943. *Suggested place.*
- [ ] **Beaches and moles in Barcelona.** Grass lies behind a thin strip of sand, and on the moles of the Olympic harbour. *Suggested place.*
- [ ] **The trade route on the Danube** cuts straight across the delta to the sea. It should follow the arms of `content/shores/danube-delta.yaml` (`arm:`). *Suggested place.*
- [ ] **Small faults at the mouth of the Guadalquivir.** Seville lacks the loop of Merlina below Coria (1100 to 1795), and Magellan's ships of 1519 cut across two loops. *Suggested place.*
- [ ] **San Francisco during the fire of 1906.** The Grand Opera House, the Valencia Street Hotel, the Hall of Justice and the Mechanics' Pavilion are missing, and the city hall stands whole until the fire is out. *Suggested place.*
- [ ] **Trier: the Mosel's width before the dams.** *Suggested place.*
- [ ] **Later journeys of Ida Pfeiffer (1851 to 1855) and Isabella Bird.** *Suggested place.*
- [ ] **The Pearl River's delta through time,** as a file in `content/shores/`. The landscape shows false water there outside Guangzhou's square. *Suggested place.*
- [ ] **San Francisco's old hills.** The ground is today's at every date, so the dunes downtown and the old top of Rincon Hill are missing. *Suggested place.*
- [ ] **The villagers of Leuthen in 1757.** No source read so far tells what became of them. A local history may. *Suggested place.*
- [ ] **Amarna's far stelae and cliffs.** Stelae A, B and F on the west bank lie outside the city's square, and the cliffs look gentler than they are. *Suggested place.*
- [ ] **Borders on the coast of their time.** World at War's borders follow today's delta of the Po, so before the 18th century some of them run over the sea. Ground beside old lagoons of the Danube delta has no state's colour. The other coasts of `content/shores/` may have the same fault. *Suggested place.*
- [ ] **War areas under a 3D city.** The areas of a war's step do not show where a 3D city is drawn, as in Paris in 1871. *Suggested place.*
- [ ] **Real years for Seville's houses.** Its houses of today have estimated years, because the Spanish cadastre's services gave no answers in December 2026. `importers/catastro.py` reads its files for Madrid, and `houses` in `derivations/seville/modern.py` could take the years from them. *Suggested place.*
- [ ] **Better heights for Cologne.** North Rhine-Westphalia's and the city's models of buildings and ground are open under "Datenlizenz Deutschland – Zero – Version 2.0", the licence of Berlin's data. They would give real heights and roofs, and finer ground. *Suggested place.*
- [ ] **Three battles of Hannibal to check.** Brizzi and Gambini's book on Lake Trasimene is still to be read. World at War's step on the Metaurus has Hasdrubal's head thrown into Hannibal's camp, but Livy says before the outposts. *Suggested place.*
- [ ] **Serbia in 924 to 926 and the border of 904.** The map shows a Serbian state while the text says it was emptied, and Bulgaria's border ends short of the stones at Narash, 20 km from Thessalonica. *Suggested place.*
- [ ] **Hiroshima and Nagasaki in the survivors' own books.** Read Hachiya, Southard and Braw in full, then set `checked`. *Suggested place.*
- [ ] **The massacre at Toxcatl and the siege of Tenochtitlan** against the books of Townsend, Restall and Hassig. *Suggested place.*
- [ ] **Hong Kong's buildings from the Lands Department.** Its terms do not say whether the data may be changed and published. Somebody has to ask. *Suggested place.*
- [ ] **York's ground and railways.** The heights come from OS Terrain 50, because the LIDAR server of the Environment Agency refused in December 2026. The station of 1841 has no rails into its hall, and the Rowntree works is one plain block. *Suggested place.*
- [ ] **Beijing's landmarks placed by hand** may stand a few hundred metres off, as ten gates did until December 2026. *Suggested place.*
- [ ] **Red Cloud, Cochise and Victorio as commanders.** Their wars have steps. *Suggested place.*
- [ ] **Leyte Gulf as Filipinos told it.** The story rests on American and Japanese accounts. *Suggested place.*
- [ ] **Read through the older French texts of wars.** Two wars had about 60 poor sentences, corrected in December 2026, and seven others had faulty ones. The rest may be as bad. *Suggested place.*
- [ ] **The deltas of the Hermus at Smyrna and of the Caicus at Pergamon** through time, as files in `content/shores/`. *Suggested place.*
- [ ] **War areas over old bays.** They follow today's coast, so Alexander's covers the Gulf of Latmos in 334 BCE. *Suggested place.*
- [ ] **Wilusa's border on Gallipoli** in 1250 BCE is a straight line across the peninsula. *Suggested place.*
- [ ] **The lakes of the Sylhet basin and Chalan Beel** in Bengal through time. *Suggested place.*
- [ ] **A drawn ground for Takashima**, where the Mongol fleet lay in 1281, and the Gyokuyo and Conlan's translation of the invasion scrolls read for the Japanese battles. *Suggested place.*
- [ ] **Giáp, Atatürk and Tōgō against their biographies.** The texts come mostly from Wikipedia. Currey, Mango, Kinross, Falk and Ogasawara are still unread. *Suggested place.*
- [ ] **Nine happenings whose war step has other dates or places**, by a rough comparison: Actium, Blenheim, Bouvines, Joan of Arc, Poltava, the sack of Rome, the Stockholm bloodbath, Zama and Zhang Qian. Look at each and correct the step or the story. *Suggested place.*
- [ ] **State names in French and Swedish.** `map.yaml` in World at War's translations lacks 678 names of states, 919 strings of commanders, 410 notes on peoples and some 230 capitals in each language, so maps show them in English. *Suggested place.*
- [ ] **104 wars with commanders lack French and Swedish**, 3,442 strings in each language. The Muslim conquest of the Levant, Caesar's civil war and Red Cliffs lack the most. Some older French files, such as those of the Napoleonic wars and the Great Northern War, are raw machine translation and leave sentences out. *Suggested place.*
- [ ] **El Tajín's six missing ball courts and its terrace walls**, once an open source gives their places. *Suggested place.*
- [ ] **Volubilis: the forts of Aïn Schkor and Sidi Moussa** and the third court by the river, once a plan gives their places. *Suggested place.*
- [ ] **Osaka: the first castle's own moats**, the grounds of Expo '70 and Kansai Airport. *Suggested place.*
- [ ] **Lyon: the traboules**, better roofs from LiDAR HD, and more states of the Rhône between 1770 and 1860. *Suggested place.*
- [ ] **Dublin: bare ground between Prince's Street and Middle Abbey Street**, and the Grand Canal broken at Mount Street. *Suggested place.*
- [ ] **Garibaldi, Dessalines and Romanos: better places** for Cormier, Tyropoion and Larissa, and the date of São José do Norte. *Suggested place.*
- [ ] **London's old Palace of Westminster in its real buildings**, with the House of Lords, the Painted Chamber and clear yards, the Tower's outer wall and lodgings, and houses in Hoxton. *Suggested place.*
- [ ] **Paris in 1871:** barricades, Père-Lachaise cemetery, more houses in Belleville and Charonne, and the Vendôme Column gone from 16 May. *Suggested place.*
- [ ] **French and Swedish for the outcomes of the American, Mysore and Irish wars** that Cornwallis fought in. *Suggested place.*
- [ ] **Jerusalem's citadel before 1099,** which the 3D city lacks, and its houses after the fall of 70, which look unharmed. *Suggested place.*
- [ ] **Taytu and Alula against Prouty's and Erlich's books,** and a Kunama or Nara voice for the raid of 1886. *Suggested place.*
- [ ] **Bly, Lindbergh and Earhart against their sources,** and the Atlantic flights of Chamberlin and Byrd in 1927. *Suggested place.*
- [ ] **Delhi:** the Magazine, the kotwali, Hindu Rao's house, Metcalfe House, Ludlow Castle and Birla House are missing, and the bridge of boats ends in the water short of Salimgarh. The stage of 1947 puts the flag on the Red Fort on 15 August, and one history of the ceremonies says 16 August. *Suggested place.*
- [ ] **Delhi's two stories against their witnesses.** Dastanbuy, Tytler and Kidwai are still to be read in full. *Suggested place.*
- [ ] **The older French of the Reconquista** is raw machine translation with plain errors. *Suggested place.*
- [ ] **El Cid and the Almoravids against Fletcher, Montaner and the full Tibyan** of Abd Allah of Granada. *Suggested place.*
- [ ] **Warsaw in the war, closer.** The footbridge over Chłodna Street, the sidings of the Umschlagplatz, the gates of the ghetto, the moving line of its wall and the streets of Muranów before 1943 are not in the 3D city, and it falls into ruin by whole years. Then read Białoszewski, Szpilman and the diaries of Czerniaków and Berg in full and set `checked`. *Suggested place.*
- [ ] **Commanders of the Warsaw Rising.** Bór-Komorowski, Chruściel, Berling and Rokossovsky have no entry. *Suggested place.*
- [ ] **Better old shores of the Pearl River delta and the Thermaic Gulf.** Find openly licensed maps of 1850 to 1950, draw the old shores of Hong Kong outside the city's square, and add the swamp of Giannitsa as a dated marsh. States leave a wedge near Hong Kong and Lantau without colour. *Suggested place.*
- [ ] **Moscow in 1812:** the 3D city shows the Kremlin already blown up in September, lacks the bridges at Dorogomilovo and over the Yauza, and labels the trading rows of 1825 "GUM". Then read Tolycheva, Caulaincourt and Stendhal's letters. *Suggested place.*
- [ ] **Baghdad in 1258:** its gates are drawn closed, and the rampart that the Mongols dug around it is missing. *Suggested place.*
- [ ] **Calakmul:** its causeways 1, 2, 7 and 8, Structures X, XVI and XVIII and eight reservoirs, once an open source gives their places. World at War has it as the Kaanul capital at all dates, but before about 635 that was Dzibanche. *Suggested place.*
- [ ] **Red Cloud and Cortés against books.** Red Cloud's autobiography (R. Eli Paul, 1997) in full, a source for Red Cloud at Platte Bridge in 1865, and a monograph on Cortés's estates for the counts of enslaved people in 1549. *Suggested place.*
- [ ] **Philadelphia:** compare the outlines of the town and the old banks of the Delaware with old maps, check the years of some 20 modern towers, and bring its derivation from 6 minutes under 5. *Suggested place.*
- [ ] **The Fens and Romney Marsh:** the barrier islands off Lincolnshire that the sea took in the 13th century, and a check of the shores against Waller (1994) and the volumes of the Fenland Survey. *Suggested place.*
- [ ] **Gaps in rivers beside the drawn shores.** `shores.py` drops pieces of river under 4 km, which leaves gaps where OpenStreetMap splits a river by name. *Suggested place.*
- [ ] **Three stories of the Wash and the Marsh:** King John's lost baggage in 1216, the flood of Wisbech in 1236 and the storm of 1287 that took Old Winchelsea. *Suggested place.*
- [ ] **Sparta and Mystras:** houses on steep ground need stepped foundations, because those of Mystras have tall walls downhill. The Eurotas needs its older bed, the wall of Nabis a better line, and Magoula a source for its age. Other mountain cities could use the new setting `crags` for bare limestone. *Suggested place.*
- [ ] **The day of Megiddo.** World at War says 16 April 1457 BCE and the battle's own story about 9 May. Decide on one. *Suggested place.*
- [ ] **Kadesh and Lachish against editions.** The Hittite tablets and Ussishkin's excavation report are still to be read. *Suggested place.*
- [ ] **Commanders of the Bronze and Iron Ages:** Thutmose III, Ramesses II, Muwatalli II, Hattusili III and Sennacherib. *Suggested place.*
- [ ] **The French of the Italian Wars,** steps 1 to 8 and 13, is raw machine translation with errors. *Suggested place.*
- [ ] **Barbarossa and de Ruyter against their own writings,** the Gazavat and the journals. Preveza in 1538, the Four Days' Battle and the raid on the Medway could be told moment by moment. *Suggested place.*
- [ ] **Palermo, Messina, Acre, Bidar and Tver** as cities, where Ibn Jubayr and Nikitin stayed. *Suggested place.*
- [ ] **Mahmud Gawan, Uzun Hasan and William II of Sicily** as commanders, next to the travellers who met them. *Suggested place.*
- [ ] **The three travellers:** compare Egeria, Ibn Jubayr and Nikitin with the editions and translations of Maraval, Broadhurst, Lurie and Semyonov. *Suggested place.*
- [ ] **The Volga delta:** its coast is blocky in 1468, when Nikitin sailed through it. *Suggested place.*
- [ ] **A story in several places:** a happening has one ground. Selma and Montgomery, or Washington and Birmingham, need several. *Suggested place.*
- [ ] **The Mall in Washington in 1963** lacks the Navy and Munitions Buildings and the trees along the Reflecting Pool. *Suggested place.*
- [ ] **Copenhagen in 1659:** the last houses outside the western rampart, which were burned before the siege. Read Terlon's and Dahlbergh's memoirs for the winter of 1658. *Suggested place.*
- [ ] **The Dead Sea:** blue wedges lie along sea level near Jericho (`dry_land` in `derivations/landscape.py`), and the levels of the Dead Sea and Lake Lisan before 1935 are missing. *Suggested place.*
- [ ] **Jericho:** published plans for the hippodrome, Kypros, Hisham's Palace and Tulul Abu el-Alayiq. Somebody who knows the place should read the texts on Joshua, the camps and the settlements. *Suggested place.*
- [ ] **Stories of Yoshitsune, Masashige and Shingen:** Ichi-no-Tani, Chihaya, Minatogawa, Kawanakajima in 1561 and Mikatagahara as battles, and Uesugi Kenshin and Ashikaga Takauji as commanders. Read the Azuma Kagami and the Gyokuyō for Yoshitsune's steps. *Suggested place.*
- [ ] **Around Kyoto:** Lake Biwa is a slab with four corners, and the trade route to the Inland Sea zigzags over land where boats went down the Yodo. *Suggested place.*
- [ ] **Names of places that move:** "Mekong Delta" stands over the sea until about 1300 BCE and "Hoabinhian culture" over the Thai bay about 6400 BCE. Such a name needs a period or a place that follows the shore. *Suggested place.*
- [ ] **The Mekong and the Chao Phraya:** Tonle Sap with its yearly flood, more of Funan's canals after Malleret and Bourdonneau, the Rangsit canals with sourced years, and the river's cuts of 1538, 1608, 1636 and 1722. The Mekong is a line above Long Xuyen and Vinh Long, although it is about 1 km wide there. *Suggested place.*
- [ ] **Londonderry, Henson and David-Néel:** read Zheutlin, Herbert, Harper and Désiré-Marchand's maps and correct the stories, then set `checked`. Londonderry needs a marker for a bicycle, and Henson and Peary could be explorers to follow. *Suggested place.*
- [ ] **Commanders nobody has begun:** Thutmose III, Ramesses II, Sennacherib, Nebuchadnezzar, Chandragupta, Ashoka, Rani Lakshmibai, Ranjit Singh, Amina, Osei Tutu, Usman dan Fodio, de Grasse, McClellan, Custer, Bór-Komorowski, Berling and Rokossovsky. *Suggested place.*
- [ ] **Events, battles and flights nobody has begun:** Seoul on 1 March 1919, Lisbon on 25 April 1974, King John's baggage in 1216, the flood at Wisbech in 1236, Old Winchelsea in 1287, Preveza in 1538, the Four Days' Battle and the Medway, and the flights of Chamberlin and Byrd in 1927. *Suggested place.*
- [ ] **Riga:** quays instead of green banks, the sand hills before the ramparts, ornaments on the art nouveau houses, and a derivation faster than its 7 minutes. *Suggested place.*
- [ ] **Fei River, Talas and Panipat in 1761:** compare World at War's texts on these wars with the stories, since some numbers differ. Read Rogers, Bielenstein and Diefenbach. Fu Jian, Xie Xuan, Gao Xianzhi, Ahmad Shah Durrani and Sadashivrao Bhau could be commanders. *Suggested place.*
- [ ] **1968:** Nanterre and the Renault works on Île Seguin are missing in Paris, and Ruzyně airport in Prague. Bratislava is not a 3D city. Dubček, Svoboda and de Gaulle could be followed. *Suggested place.*
- [ ] **Caillié, Burton and Speke, Stanley:** compare Stanley's numbers and fights with Jeal's biography and the published diaries of Stanley and Frank Pocock, and look for oral histories of Bumbireh and the Congo towns. Cameron's crossing of 1873 to 1875 is missing. *Suggested place.*
- [ ] **Lake Tanganyika** has a coarse outline: Ujiji and Kasenge island lie on land, 5 to 11 km from the water. *Suggested place.*

## Priority 3: open to everyone

- [ ] **A draft mark** on content that nobody has checked, with a link to correct it.
- [ ] **Corrections with a source:** a form from the map, previews for pull requests from outside, a guide to running the site, and reviewers for regions.
- [ ] **Editing directly in the app.** Every change needs a source, and its reason and source are kept with it.
- [ ] **No patches missing in the roads and streets of cities.** Go through the cities that exist and estimate what is missing, and show each street for as long as it was used. The rule holds for new cities already. London is done: `derivations/london/streets.py` fills blocks that lost their streets, and `whole=True` in `today.ways` keeps a road whole from end to end and leaves out short openings between two tunnels. The other cities still have roads whose parts begin in different years. *Suggested next:* turn `whole` on for all of them, which needs each to be derived again.
- [ ] **A call for contributors,** once the above works.
- [ ] **More free storage** before paying: Zenodo or GitHub for old releases, and an application to Cloudflare's Project Alexandria.

## Priority 4: the end goal

- [ ] **Every editor argues the case for a change with a language model,** long after everything else here.
