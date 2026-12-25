# Historic roads of Africa south of the Sahara

## Which open datasets hold the lines of old roads, and under what licence?

### Takeaway
No open dataset gives a year of building for each road. The only good open lines found are those of Kenya from the 1950s to the 1980s (CC BY 4.0); the sets for all of Africa come from small Michelin maps from 1966 on, and most have licences that forbid commercial use.

### Cited Findings
- Kenya: over 56,000 km of roads from 449 maps at 1:50,000 and 71 at 1:100,000, 1950s to 1980s, CC BY 4.0. [TRR228DB](https://www.trr228db.uni-koeln.de/search/view.php?doiID=37)
- All Africa, 1966 and 1990: roads read by a neural network from Michelin maps at 1:4,000,000; 98.8 % of them lie within 5 km of a road on the map; CC BY-NC 4.0. [Müller-Crepon, Hunziker and Cederman](https://pmc.ncbi.nlm.nih.gov/articles/PMC7797612)
- All Africa, 23 points in time since 1966: the public repository holds travel times on a 5 km grid, not lines. [State reach](https://github.com/carl-mc/state_reach_africa)
- All Africa, 1970s, 1980s and 1990s: shapefiles of the main roads, at Princeton. The set of the 1990s is "In Copyright" and free for "non-commercial" research only. [1970s](https://geodiscovery.uwm.edu/catalog/princeton-qb98mq99s), [1980s](https://geodiscovery.uwm.edu/catalog/princeton-kk91fw09g), [1990s](https://maps.princeton.edu/catalog/princeton-ft849114b)
- 15 coastal countries, 1970-2008: a GIS archive of 91.8 MB under CC BY 4.0; its page does not describe the lines. [Storeygard, World Bank Data Catalog](https://datacatalog.worldbank.org/search/dataset/0039083/farther-on-down-the-road-transport-costs-trade-and-urban-growth)
- Jedwab and Storeygard's deposit holds lengths for each country and no lines, CC0. [DataCite](https://api.datacite.org/dois/10.7910/dvn/ymae0j)
- Caravan routes: OWTRAD has links between stops with spans of years, CC BY-NC 2.5. [OWTRAD Africa](http://www.ciolek.com/OWTRAD/DATA/oddda-africa.html)
- East African caravan routes on a georeferenced map of 1870. [Wakefield](https://geodiscovery.uwm.edu/catalog/princeton-dcbc386w916)
- Italian East Africa: a map of the finished roads was printed in Annali dell'Africa Italiana, 1939, no. 4; it was digitised for a study. [Bertazzini, LSE working paper 272](https://www.lse.ac.uk/asset-library/information/wp272.pdf)

### Inferences
- A road on a map is proof that it was there when the map was surveyed, not of when it was built. Map series can therefore only give "there by".
- For the atlas, the Kenyan set can be used as it is. The Michelin sets can serve for comparison, but their licences do not fit CC BY-SA, and at 1:4,000,000 a line can lie kilometres off.

### Gaps
- Harvard Dataverse, openICPSR, Berkeley and MIT refused automated reading, so what their archives hold was not seen.
- No road layer was found for Herranz-Loncán and Fourie (their work on the Cape is on railways), nor one published by Jedwab, Kerby and Moradi.
- Colonial surveys and US Army maps were not catalogued sheet by sheet. The French 1:200,000 series and the 1902 map of the Cape Colony were seen only as search results.

## Which roads are individually documented, with dates?

### Takeaway
The roads file has 158 entries, 83 of them with a year from a source. The dates are good for the passes of the Cape and for 20th-century roads that the World Bank paid for. They are thin for roads before the colonial period, where even the best sources give a century or a reign.

### Cited Findings
- **Asante:** "Between the 18th and 19th centuries, the Asante Empire built and maintained a system of eight roads" from Kumasi; two to the south-west were in use by 1701-1710, and the 6th and 7th were rebuilt from 1816. [Wikipedia, after Wilks](https://en.wikipedia.org/wiki/Roads_of_the_Asante_Empire)
- **Buganda:** each district chief kept up a road some four yards wide from the capital to his seat; that of Budu was "nearly a hundred miles long". [Roscoe 1911](https://archive.org/stream/bagandaaccountof00roscuoft/bagandaaccountof00roscuoft_djvu.txt)
- **Bokoni:** stone-walled settlements with paths, about 1500 to the 1820s. [The Conversation](https://theconversation.com/south-africa-risks-losing-rich-insights-into-an-ancient-farming-society-129914)
- **Darb el-Arba'in:** Kobbei, Selima, Kharga, Asyut; most used from the 2nd century BC to the 4th century AD according to one study, and described again in the 10th century, 1698 and 1793. [Wikipedia](https://en.wikipedia.org/wiki/Darb_El_Arba%27%C4%ABn)
- **Ethiopia, Tewodros:** the emperor's road to Maqdala is called the country's first modern road. [Innovation and Change, part 7](https://twlethiopia.org/article/7-tewodros-as-innovator-cannon-roads-boats-and-foreign-craftsmen/) A reporter with the British in 1868 found it "almost as good as could have been made by our own engineers". [Henty](https://www.gutenberg.org/cache/epub/39470/pg39470.txt)
- **Ethiopia, Menelik:** roads from Addis Ababa to Addis Alem and from Harar to Dire Dawa, "early in the twentieth century". [Part 12](https://twlethiopia.org/article/12-menilek-the-building-of-bridges-roads-and-the-railway/)
- **Conflict on the Italian roads:** one study has the main sections of five great roads finished before the rains of 1936. [Bertazzini](https://www.lse.ac.uk/asset-library/information/wp272.pdf) Another says they were ordered on 19 May 1936, two of them to be passable by 30 June 1937 and all to be finished by the end of 1938. [Guaralda](https://qattara.it/files/foto/download/it/351_vie-dell'impero.pdf)
- **Cape passes:** Sir Lowry's 1830, Franschhoek 1825, Montagu 1847, Bain's Kloof 1853, Meiringspoort 1858, Seweweekspoort 1862, Katberg 1866, Swartberg 1888 and more; each source is in the roads file. [Heritage Portal on de Smidt](https://www.theheritageportal.co.za/article/adam-de-smidt-gentlemanly-engineer-tough-environment), [Bain's Kloof](https://bainskloof.com/history/history-4/index.html)
- **Stevenson Road:** it "was never completed"; only some sixty miles from Lake Nyasa were roughly cleared. [Johnston 1897](https://archive.org/stream/britishcentral00john/britishcentral00john_djvu.txt)
- **British colonies:** the motor road Kumasi-Tamale was finished in 1920. [ASC Leiden](https://ascleiden.nl/publications/road-development-construction-and-use-great-north-road-gold-coast-ghana) Motors ran on a new road from Ibadan to Oyo from January 1907. [Commercial Motor 1909](https://archive.commercialmotor.com/article/1st-april-1909/2/motor-transport-in-southern-nigeria) Dodoma-Iringa, Dodoma-Arusha, Iringa-Tukuyu and the Great North Road of Northern Rhodesia were being built in November 1928. [Hansard](https://api.parliament.uk/historic-hansard/commons/1928/nov/26/east-african-loan-act)
- **Tanzam Highway:** "built from 1968 to 1973 in several stages". [Wikipedia](https://en.wikipedia.org/wiki/Tanzam_Highway)
- **Across the Sahara by motor:** the Tanezrouft track was marked out from Adrar in February 1926. [Wikipedia](https://en.wikipedia.org/wiki/Georges_Estienne) The Trans-Sahara Highway was proposed in 1962 and had under 100 km of track left in 2023. [Wikipedia](https://en.wikipedia.org/wiki/Trans-Sahara_Highway)

### Inferences
- Many "built" years of the 20th century are years of paving or rebuilding. An older track usually lay there, so the atlas should not let such a road appear from nothing in that year.
- The Stevenson Road should not be drawn as a road from lake to lake, though maps of the time may show it so.
- The caravan routes are certain as links between places, but their drawn line is not. They belong with routes, not with built roads.

### Gaps
- Nothing usable was opened for Dahomey's royal road, Benin City, Rwanda's old roads, the voortrekker roads, the German colonies, Angola, Mozambique or Gabon, and only little for the French and Belgian colonies between the wars.
- Madagascar's route de l'Est (Tamatave-Tananarive) is missing from the roads file: the search results gave 1901 or 1902, but no page saying so could be opened.
- For Asante, Wilks (Asante in the Nineteenth Century) is the work to read. For many Cape passes Wikipedia was the only source opened, and the entries say so.
- Two more roads of Tewodros, to Gondar and Gojjam, were seen only in search results.

## Which roads were abandoned or replaced, and when?

### Takeaway
Few sources date an end. The clear cases are passes that a better pass replaced, and roads that lost their long-distance traffic to a railway.

### Cited Findings
- The Gantouw served "until 1830", when Sir Lowry's Pass took over. [Heritage Portal](https://www.theheritageportal.co.za/article/brief-history-roads-south-africa-beginning)
- The Montagu Pass (1847) replaced the Cradock Pass, and the Robinson Pass (1869) the Attaquas Kloof. [Contree](https://newcontree.org.za/index.php/nc/article/download/536/632) The Outeniqua Pass, built 1943-1951, then replaced the Montagu Pass as the main road. [Wikipedia](https://en.wikipedia.org/wiki/Outeniqua_Pass)
- The road from Cape Town to Kimberley was essential until the first train came on 28 November 1885. [Heritage Portal](https://www.theheritageportal.co.za/article/brief-history-roads-south-africa-beginning)
- The Mackinnon-Sclater road from Mombasa to Busia, begun in 1890, "fell into disuse between 1896 and 1901 after the Uganda Railway overtook it". [Wikipedia](https://en.wikipedia.org/wiki/Mackinnon-Sclater_road)
- Asante's southern roads partly fell into ruin in the late 19th century, and the northern ones fell into disuse by its end; the motor road follows the 6th road almost all the way. [Wikipedia](https://en.wikipedia.org/wiki/Roads_of_the_Asante_Empire)
- Italy's roads in Ethiopia decayed after 1941 for want of upkeep, until many were "virtually impassable during the rainy season". [World Bank 1957](http://documents.worldbank.org/curated/en/740851468036356272/text/multi0page.txt)
- North of Mpika, the name Great North Road moved from the Kasama-Mbala line to the Nakonde line when that was upgraded in the 1960s. [Wikipedia](https://en.wikipedia.org/wiki/Great_North_Road,_Zambia)
- The desert road from Tindouf to Zouérat was closed in 1963 and opened again by 2019. [Wikipedia](https://en.wikipedia.org/wiki/Trans-Sahara_Highway)

### Inferences
- "Replaced" mostly means that a road lost its rank as main road. The Montagu, Bain's Kloof and Du Toitskloof passes are still there, so they should not vanish from the map.

### Gaps
- No opened source gives a last year for any of the Saharan caravan routes or for the road from Bagamoyo to Ujiji.
