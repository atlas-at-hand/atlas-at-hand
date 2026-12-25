# Most historic roads have no date

Only a small part of the world's roads can be dated from sources, and nearly all of that part is young. The makers of GRIP4, a dataset of the roads of the whole world, write that "information on the year of construction was not available in the data sources" they used ([GRIP4 paper](https://iopscience.iop.org/article/10.1088/1748-9326/aabd42)). In OpenStreetMap, about 0.3 % of the pieces in the eight main road classes have a start date. For motorway pieces it is 10.4 % ([OpenStreetMap counts](https://taginfo.openstreetmap.org/tags/highway=motorway#combinations)). For Rome, the authors of the best dataset say that it "cannot show the growth and change over time of Roman roads" ([de Soto et al. 2025](https://ddd.uab.cat/pub/artpub/2025/322405/sciendata_a2025v12n1art1731.pdf)). **An atlas that never guesses can still draw a lot, if it changes what a line says.** Many lines can truthfully say "this road was on a map of 1850" or "this road was used in this period". Few can say "built in 1850". The end of a road is the weakest point everywhere: among 8,507 entries collected for this report, only 60 have an end year. The price of accuracy is a much emptier map, above all outside Europe and before about 1990. The atlas must say on the map that an empty area means "not documented", not "no roads".

## 1. The answer in short: many roads can be proved, few can be dated

**Three kinds of proof exist, and they must not be mixed.** The first is a year of building or opening. The second is a dated map or text that shows the road: it proves that the road was there then, not when it was built. The third is a period, such as "Roman" or "650 to 950", which comes from archaeology or old books. Each needs its own words on the map.

| What the line may say | What proves it | How much there is |
|---|---|---|
| "Opened in 1958" | Road authority, archive, inscription | Good for motorways, for paved roads in parts of Germany, and for single famous roads |
| "On the map of 1850" | A dated map | Good for France, the Netherlands, Spain, Portugal and Galicia; maps wait to be traced for much of the rest |
| "In use 1250 to 1350" | Archaeology, old travel books, post lists | Good for the Levant, Tang China and the Roman Empire as one picture |

**What was collected.** The ten road files hold 8,507 entries, and 7,071 have a year of building or opening ([road files](../research_notes/Historic%20roads%20of%20the%20world/)). That number looks better than it is. Of these, 2,867 are groups of stretches of the US interstates, and most of the others are motorways too. Only 1,411 dated entries are not motorways or similar fast roads. Of those, 915 lie in central and eastern Europe, mostly German paved roads of about 1750 to 1900. **Only 88 of all dated entries are older than 1750.**

**How sure the entries are.** 1,439 entries are marked high confidence, 6,564 medium and 504 low. 1,726 rest on Wikipedia alone. A random check of 80 dated entries found the date of 57 in their sources. Another 21 pages refused automated reading, and 2 are not settled. All 2,867 interstate entries match the federal file. So the check found no wrong entry, but it could not test 23 of the 80. In some 240 entries the source may only say "about", "by" or "between", so those years are not exact ([checks](../research_notes/Historic%20roads%20of%20the%20world/CHECKS.md)). 842 entries are not in the public files, because their sources do not allow it or do not say.

**A year in the files is not always a year of building.** Some are the year of a name, an order or a service. The Lincoln Highway has 1913, but that is when a route over existing roads was announced ([FHWA](https://web.archive.org/web/2020id_/https://www.fhwa.dot.gov/infrastructure/lincoln.cfm)). Route 66 has 1926, when existing roads got a number ([NPS](https://www.nps.gov/orgs/1453/route-66-history.htm)). The five Qin highways have 220 BCE, the year of the order to build them ([Phoenix News](https://news.ifeng.com/c/8uunnLWgA2B)). The Swedish post of 1636 is a service, not a road ([Postmuseum](https://www.postmuseum.se/bocker/1965/1965_6-117-124_Heurgren.pdf)). Each entry's words and note must be read before its year goes on the map.

**What cannot be dated.** No source gives years for most main roads that grew out of older tracks. This includes the medieval roads of Europe, the caravan roads of the Sahara, the Mughal roads, the Inca roads and the old roads of Japan. For these, a century or a first mention is the best there is.

**Ends are almost unknown.** Even the 60 end years are not all real ends. Route 66 lost its status in 1985 ([NPS](https://www.nps.gov/articles/demise-and-resurgence-of-interest-in-route-66.htm)). Japan's national roads of the Meiji time ended as a legal class in 1919 ([MLIT](https://www.mlit.go.jp/road/michi-re/4-2.htm)). Sweden's Skalstuguvägen lost its place to another road in 1958, but it is still a minor road. The data needs two different fields: "lost its rank" and "no longer used".

## 2. Five things the atlas should stop drawing

| Drawn today | What the sources say | What to do |
|---|---|---|
| Old ways estimated from today's roads | No source supports them | Remove them |
| Car roads with guessed years | The data has no years of building | Replace the guess with the year of the source map, or a real opening date |
| Roman roads from the conquest until today | The conquest is only the earliest possible date; most ends are unknown | One picture, "as known, about 150 CE" |
| Viabundus roads outside its period and areas | Studied for 1350 to 1650, and only thorough in some areas | Draw only those years and areas |
| One line for roads that never had one course | The sources say there was no single line | Draw only the proven stretches |

**Estimated old ways made from today's roads.** A modern road shows where people drive now. It does not show that a road ran there in 1200. Nothing in the notes gives a rule that turns one into the other. Sources also show that old roads moved. On Karlstad-Torsby in Värmland, only short pieces lie where they first did, because the old road ran nearer the lake ([Länsstyrelsen Värmland](http://ext-dokument.lansstyrelsen.se/Varmland/Dokumentarkiv/Kulturmiljo/Kulturvagar/vag_908.pdf)). These lines should go.

**Car roads with guessed years.** The dataset behind them, GRIP4, has no years of building, but it has something honest that the atlas already stores and does not read. The field `gp_rsy` is the "Year the data source describes" ([GRIP4](https://zenodo.org/records/6420961)). With it, a road can be shown as "on a map of 2011". This gives a latest possible date. In the atlas's own files, 46 % of the highways come from a source of 2011 and 43 % from one of 2015. The oldest sources are of 1995 and 1997. **So most of the world's car roads would first appear between about 1997 and 2015**, unless a better source is added. That is what the evidence supports.

**Roman roads.** The lower limit in the data of Itiner-e is the date when each region became a province, not a date of building. The network is that of the empire at its largest, "ca. 150 CE". The upper limit is 400 CE ([de Soto et al. 2025](https://ddd.uab.cat/pub/artpub/2025/322405/sciendata_a2025v12n1art1731.pdf)). In the export of 20 December 2026, only 7,910 of 298,938 km have a start date (2.6 %), and 2,814 km an end date (0.9 %) ([Itiner-e](https://itiner-e.org/)). The course is also uncertain: 2.7 % of the length is certain, 89.8 % conjectured and 7.4 % hypothetical. This report recommends four steps. Draw the network from about 150 to 400 CE as "Roman roads as known, about 150 CE". Leave out the hypothetical roads. Before 150, draw only roads with their own dated source. After 400, draw a road only where another source proves later use. One choice remains for you: if "never guess" also means that the course must be certain, only 2.7 % of the Roman network is left. Otherwise the conjectured roads must look different from the certain ones.

One field is easy to misread. "Construction period" covers a fifth of the length, but it mostly names the earliest dated milestone. It is honest as "in use by", not as "built in". And the lines in Britain seem to lie about 100 m too far east. One independent author, whose work is not peer reviewed, found this and offers a corrected file ([Hotham 2026](https://zenodo.org/records/23673516)).

**Viabundus.** It covers 1350 to 1650 ([Viabundus](https://www.landesgeschichte.uni-goettingen.de/handelsstrassen/info.php)). The atlas shows it from 1200 to about 1900, which its makers do not claim. An empty year field proves nothing. When it is empty, "it is assumed that it existed for the entire period" ([documentation](https://www.landesgeschichte.uni-goettingen.de/handelsstrassen/documentation/Viabundus_Documentation_v2.1.pdf)). The work is thorough for the Netherlands, Denmark, Lower Saxony, Schleswig-Holstein, Thuringia, Saxony-Anhalt, Brandenburg, Mecklenburg-Vorpommern, Hesse, North Rhine-Westphalia and parts of Poland. Elsewhere, as in southern Germany, Bohemia and most of Poland, the lines are a rough copy of a book of 1962, in certainty class 3 of 3. Those should not be drawn as exact. Even in Denmark the lines were partly traced from maps of 1842 to 1899, so the course is younger than the period ([Viabundus Denmark](https://www.landesgeschichte.uni-goettingen.de/handelsstrassen/documentation/Viabundus_Documentation%20DK.pdf)).

**Roads that never had one fixed course.** Each of these is a real historic way, but one line for it is false:

| Road | What the source says | What can be drawn |
|---|---|---|
| Eriksgata, Sweden | The law names the places where the king was handed over, not the road between them ([Wikipedia](https://sv.wikipedia.org/wiki/Eriksgata)) | The proven stretches, listed in section 4 |
| Hærvejen, Denmark | Never one fixed road; the single line comes from a book of 1930 ([Lex.dk](https://lex.dk/H%C3%A6rvejen)) | The Viabundus roads of 1350 to 1650 |
| The Ridgeway, England | At Uffington there was "no certain evidence of its prehistoric origins", and at Overton it could be post-Roman ([Bell et al. 2020](https://centaur.reading.ac.uk/86955/12/Trackways.%20revised%20final%20%203.4.20.pdf)) | Nothing with a prehistoric date |
| Icknield Way, England | "A broad corridor" with parallel ways ([Oksanen and Brookes 2025](https://discovery.ucl.ac.uk/id/eprint/10207831)) | Nothing as one line |
| El Camino Real, California | Its "exact route was not fixed"; the marked road with bells is of 1906 and later ([PBS SoCal](https://pbssocal.org/shows/lost-la/how-el-camino-real-californias-royal-road-was-invented)) | Nothing as one line |
| Via Imperii, Germany | Its course is "anachronistisch rekonstruiert" (rebuilt out of its time) ([Wikipedia](https://de.wikipedia.org/wiki/Via_Imperii)) | Nothing as one line |
| Ätrastigen, Sweden | Never one single road ([Wikipedia](https://sv.wikipedia.org/wiki/Ätrastigen)) | Nothing as one line |
| Damascus pilgrim road | A track "that sprawled over a wide area", by Aqaba first and by Ma'an from the 16th century ([Kennedy and Petersen](https://archive.aramcoworld.com/issue/200401/guardians.of.the.pilgrim.wells-damascus.to.aqaba.htm)) | Two ways, shown as routes |
| Persian Royal Road | "The exact course of the road is not known" ([Livius](https://livius.org/articles/concept/royal-road)) | Its known places, in order |
| Stevenson Road, central Africa | "Was never completed" ([Johnston 1897](https://archive.org/stream/britishcentral00john/britishcentral00john_djvu.txt)) | Not as a road from lake to lake |

The same care is needed for trade and caravan routes. The link between two places can be certain while the line between them is not. They belong in the layer of routes, dashed, and not among built roads.

## 3. What can be drawn truthfully now, by period and region

The tables name only sources with an open licence, unless a remark says otherwise. "Not opened" means that the page about the dataset was read, or its public record, but not the files. **Nearly all files still have to be downloaded and looked at before anyone relies on them.**

**For how long may a road stay on the map?** This is the report's own rule, drawn from the evidence above. A road with a known opening that still exists can be drawn from that year until today. A road known from one dated map can be drawn only at that date. If the same line is on two dated maps, it can be drawn from the first to the second. After the last proof it goes off the map, or it gets the words "not known after this year". That does not say that the road ended.

### Before 1500: a few single roads and a handful of networks

| Region | Years | What the line may say | Source | Licence |
|---|---|---|---|---|
| Egypt, quarry road at Lake Moeris | 2500 to 2100 BCE | Built in this span | [ASCE](https://asce.org/about-civil-engineering/history-and-heritage/historic-landmarks/lake-moeris-quarry-road) | A fact, not a dataset |
| Ireland, Corlea trackway | 148 BCE, "a short time" | Built in that year, then sank into the bog | [Heritage Ireland](https://heritageireland.ie/places-to-visit/corlea-trackway-visitor-centre/) | A fact, not a dataset |
| Italy and southern Gaul, single Roman roads | From the year of each road | Built in: Appia to Capua 312 BCE ([EB 1911](https://en.wikisource.org/wiki/1911_Encyclop%C3%A6dia_Britannica/Appia,_Via)), Flaminia 220 ([EB 1911](https://en.wikisource.org/wiki/1911_Encyclop%C3%A6dia_Britannica/Flaminia,_Via)), Aemilia 187 ([EB 1911](https://en.wikisource.org/wiki/1911_Encyclop%C3%A6dia_Britannica/Aemilia,_Via)), Postumia 148 ([EB 1911](https://en.wikisource.org/wiki/1911_Encyclop%C3%A6dia_Britannica/Postumia,_Via)), Domitia 118 ([French ministry of culture](https://www.culture.gouv.fr/regions/drac-occitanie/Ressources-documentaires/Publications/Collection-DUO/La-voie-Domitienne-du-Rhone-aux-Pyrenees-Archeologie-de-la-route-en-Languedoc)) | Lines from [Itiner-e](https://itiner-e.org/) | CC BY 4.0 |
| Roman Empire | About 150 to 400 CE | "As known, about 150 CE", with certainty shown | [Itiner-e](https://itiner-e.org/) | CC BY 4.0 (see section 6) |
| Han China, the Silk Road | 202 BCE to 9 CE and 25 to 220 CE | In use in the period; the course between points is partly rebuilt ([paper](https://www.sciengine.com/doi/pdf/BBBC4959F16249AA9BE346F6D1365231)) | [Science Data Bank](https://doi.org/10.57760/sciencedb.611) | CC BY 4.0 |
| Tang China to Kazakhstan | 618 to 907 | Official road from its start year to its end year. 618 means "already there" ([paper](https://www.sciengine.com/doi/pdf/AF51F8195E09421E83C0CB542F4180E1)) | [Science Data Bank](https://doi.org/10.57760/sciencedb.587) | CC BY 4.0 |
| The Levant | 650-950, 950-1250, 1250-1350, 1350-1517 | In use in the period, with certainty shown | [VIA-TARIQ](https://doi.org/10.5281/zenodo.21981430) | CC BY 4.0 |
| Asia, ways of 15 travellers | 1218 to 1353 | "This traveller went this way" | [Science Data Bank](https://doi.org/10.57760/sciencedb.622) | CC BY 4.0 |
| Beijing to Tibet | 1271 to 1368 | Post road of the Yuan dynasty | [Science Data Bank](https://doi.org/10.57760/sciencedb.j00001.01789) | CC BY-SA 4.0 |
| England and Wales | About 1400 | On the Gough Map, with the period of the oldest proof | [Archaeology Data Service](https://archaeologydataservice.ac.uk/archives/collections/view/1007268/) | CC BY 4.0 |
| Northern Europe, studied areas | 1350 to 1650 | Main road of the period | [Viabundus 2.1](https://doi.org/10.5281/zenodo.25012263) | CC BY 4.0 |

Three remarks. In the Levant data few lines are certain: 107 of 543 in the first period and 103 of 630 in the last. The Gough data also tells what happened after Rome in England. **Of its 4,542 km, 1,612 km are Roman roads still in use about 1400** ([Oksanen and Brookes 2025](https://discovery.ucl.ac.uk/10207831/1/1-s2.0-S0305440325000767-main.pdf)). But a road missing from it is not proved unused. The Tang end year is the official end, even where people went on using the road.

### 1500 to 1900: dated snapshots, and years of building in few places

| Region | Years | What the line may say | Source | Licence |
|---|---|---|---|---|
| Spain | 1546 | In Villuga's road book. It "does not list all roads" ([P. Robins](https://www.peterrobins.co.uk/itineraries/villuga.html)) | [Zenodo](https://zenodo.org/records/8239461) | CC BY 4.0 |
| Ukraine, the steppe | Mid-1600s | On Beauplan's maps | [Marquette University](https://epublications.marquette.edu/ottoman_bszlak/6) | CC BY 4.0 |
| Istanbul to Sofia | 16th and 19th centuries | In use then; part of the line is a model and must be left out | [Zenodo](https://doi.org/10.5281/zenodo.7079747) | CC BY 4.0 |
| France | Second half of the 18th century | On the Cassini map | [Harvard Dataverse](https://doi.org/10.7910/DVN/28674) | CC0 or CC BY (see section 6) |
| Netherlands | 1850 | On the military map: paved and gravel roads | [RCE](https://nationaalgeoregister.nl/geonetwork/srv/api/records/322bd4e0-1575-4458-bbc3-a06542b224a6) | Public domain |
| Spain and Portugal | About 1850 to 1865 | On the maps of Dufour and Folque | [Mercator-e](https://fabricadesites.fcsh.unl.pt/mercator-e/results-2/xixth-century-roads/) | CC BY 4.0 |
| Galicia and Austrian Silesia | Mid-1800s; the years of the sheets are still to be found | On the second military survey | [Mendeley Data](https://data.mendeley.com/datasets/j9mvw2zwgf/2) | CC BY 4.0 |
| South-west Finland | 1870 to 1907 | On the Senate Atlas, main and parish roads | [Zenodo](https://zenodo.org/records/10982101) | CC BY 4.0 |
| Norway, 48 protected roads | From 1665, each from its own year | Built in, official | Years: [Statens vegvesen](https://www.vegvesen.no/vegprosjekter/historiske-veier/); lines: [Askeladden](https://kartkatalog.geonorge.no/metadata/c72906a0-2bc2-41d7-bea2-c92d368e3c49) | Lines NLOD 1.0; none stated for the list of years |
| Switzerland | Where the name or PDF of a route gives a year | Built in | [IVS](https://ckan.opendata.swiss/dataset/bundesinventar-der-historischen-verkehrswege-der-schweiz-ivs) | Open, also commercial ([terms](https://opendata.swiss/en/terms-of-use)) |
| Sydney | 1877, 1890, 1903 | On the map of that year; vanished streets are missing | [figshare](https://springernature.figshare.com/articles/dataset/Sydney_Road_Network/20189531) | CC0, but check OpenStreetMap's licence |

**Years without lines.** For many roads the year is known, but no open line was found. Someone must draw the line from an old map, not from today's road.

| Region | Years that are known | Where a line could come from |
|---|---|---|
| Prussia and its neighbours | About 1,000 dated stretches listed by volunteers, many with a link to the official gazette ([OpenHistoricalMap wiki](https://wiki.openstreetmap.org/wiki/OpenHistoricalMap/Projects/Germany/Highways)). Berlin-Potsdam: 1795 ([Ambrosius and Horn 2012](https://www.potsdam.de/system/files/documents/2012_kulturstrassen_ambrosius-horn_chausseehaeuser_-_meilensteine.pdf)) | Some lines are in OpenHistoricalMap itself; no other line set was found |
| Baden | A chronicle of 1878 tells the story of each of 324 public roads, with ends as well as beginnings ([Baer 1878](http://g-boll.de/Geschichte/Literatur/Chronik_ueber_Strassenbau_und_Strassenverkehr.pdf)) | No open line set was found |
| Denmark | First paved highway 1775; the network of about 1,350 km finished by 1867 ([Den danske vej i 200 år](https://www.vejhistorie.dk/wp-content/uploads/2023/08/Den-danske-vej-i-200-aar-september-1993.pdf)) | Maps at 1:20,000 of 1842 to 1899 ([Royal Danish Library](https://loar.kb.dk/handle/1902/49086)) |
| Norway | See the 48 protected roads above | County maps from 1826 on, CC BY 4.0 ([Geonorge](https://kartkatalog.geonorge.no/metadata/f0ef87bf-91a1-4f00-b864-9655d3d7c1de)) |
| Scotland | 25 military roads of 1727 to 1790, by year of completion ([Roy's Roads](https://roysroads.co.uk/completion-dates.html)) | Ask the author of Roy's Roads |
| British India and Burma | Years by stretch, as for the Grand Trunk Road ([Imperial Gazetteer III](https://archive.org/download/imperialgazettee03grea/imperialgazettee03grea_djvu.txt)) | About 19,000 old sheets, CC BY 4.0 ([Zenodo](https://zenodo.org/records/14028889)); Burma is already placed on the globe ([Zenodo](https://zenodo.org/records/11367062)) |
| Palestine and Asia Minor | A few carriage roads of the 1800s, such as Trabzon-Erzurum 1871/72 ([Çetin](https://dergipark.org.tr/tr/download/article-file/217559)) | Survey of 1871 to 1877, CC BY 3.0 ([PANGAEA](https://doi.pangaea.de/10.1594/PANGAEA.819656)); Kiepert's map of 1902 to 1916, public domain ([Berkeley](https://geodata.lib.berkeley.edu/catalog/stanford-vr945vt6563)) |
| United States | The National Road reached Wheeling in 1818 ([FHWA](https://web.archive.org/web/2020id_/https://www.fhwa.dot.gov/infrastructure/back0103.cfm)) | Official maps from 1884 on, public domain ([USGS](https://www.usgs.gov/programs/national-geospatial-program/historical-topographic-maps-preserving-past)) |
| New South Wales | Exact dates from 1789 on ([RTA Thematic History](https://www.transport.nsw.gov.au/system/files/media/documents/2023/thematic-history-rta2006.pdf)) | No open line set was found outside Sydney |

One warning about Spain: the six great royal roads must not appear as finished before the 1830s. About 40 % of them was still unbuilt in 1801 ([Reguera 1999](https://documat.unirioja.es/descarga/articulo/62234.pdf)).

### After 1900: motorways well, ordinary roads only as snapshots

| Region | Years | What the line may say | Source | Licence |
|---|---|---|---|---|
| Europe without Belarus, Ukraine, Russia and Turkey | 1956/57, 1970, 1980, 1990, 2000, 2012 | "Between the maps of 1970 and 1980" | [Harvard Dataverse INFPSE](https://doi.org/10.7910/DVN/INFPSE), not opened | CC0 ([record](https://api.datacite.org/dois/10.7910/DVN/INFPSE)) |
| World | Mostly 1997 to 2015 | "On a map of that year" | [GRIP4](https://zenodo.org/records/6420961), already in the atlas | CC BY 4.0 or CC0 |
| Netherlands, motorways | 1937 to 2017 | Opened on that day | [RCE](https://www.nationaalgeoregister.nl/geonetwork/srv/api/records/d707c2fa-0aaf-4122-88f5-31c0852a4c1d) | Public domain |
| Poland, fast roads | 1936 to 2023 | Opened on that day | [HiRoN-PL](https://zenodo.org/records/19570041) | CC BY 4.0; OpenStreetMap's licence may apply too |
| Austria, motorways | 1942 to 2026 | Opened on that day, official and complete | [Austrian ministry](https://www.bmimi.gv.at/dam/jcr:95841203-b1f8-4613-b55d-fe9bc09f5dbe/Statistik_Strasse_Verkehr_2026_UA.pdf) | None stated; lines from OpenStreetMap (ODbL) |
| West Germany, motorways | 1960 to 1970 | Opened in that year, official | [Bundestag](https://dserver.bundestag.de/btd/06/021/0602105.pdf) | None stated; lines from OpenStreetMap (ODbL) |
| Denmark, motorways | 1956 to 1994 | Opened on that day, road directorate | [Det store H](https://www.vejhistorie.dk/wp-content/uploads/2016/04/Det-store-H-en-motorvejshistorie-i-billeder-Vejdirektoratet-1994.pdf) | None stated; lines from OpenStreetMap (ODbL) |
| South Korea, motorways | 1968 to 1999 | Opened on that day | Days: [National Archives](https://theme.archives.go.kr/next/gyeongbu/roadChronological01.do); lines: [Expressway Corporation](https://www.data.go.kr/data/15062048/openapi.do) | Lines without limits; days not stated |
| China, national roads | 1962, 1980, 1990, 1999, 2005, 2010; perhaps 1924 | "On the map of that year" ([working paper](https://www.theigc.org/wp-content/uploads/2012/03/Baum-Snow-Et-Al-2012-Working-Paper.pdf)) | [Harvard Dataverse](https://doi.org/10.7910/DVN/FAZJE4), not opened | CC0 |
| Kenya | 1950s to 1980s | "On a map of these years" | [TRR228DB](https://www.trr228db.uni-koeln.de/search/view.php?doiID=37) | CC BY 4.0 |
| Skellefteå, Sweden | About 1900 and about 1960 | "About 1900" and "about 1960" | [1900](https://data-skelleftea.opendata.arcgis.com/datasets/b3b12f52941245b5aa29496f645fde88_250), [1960](https://data-skelleftea.opendata.arcgis.com/datasets/b3b12f52941245b5aa29496f645fde88_260) | CC BY 4.0 |

The United States and the United Kingdom also have opening dates for most motorway stretches, but their terms are not clear or not open (section 5).

The European set is the best single find, with four limits ([Stelder 2013](https://www.econstor.eu/bitstream/10419/124048/1/ERSA2013_00800.pdf)). Its "1955" is really 1956 and 1957. The Baltic states in "1955" are a copy of 1970 and prove nothing. A road that a later map dropped keeps its old code, so the set does not show ends. A small road missing from such a map may still have been there. Stelder describes what is probably this same network, but no page says so outright.

## 4. Sweden: single stretches are proved, but no full network is ready to draw

**No opened source gives a full list of Swedish main roads with dates.** What exists is good proof for short stretches, a few long roads and many maps. Most old roads have a first mention or an archaeological date, not a year of building. Three rules follow. Draw the Eriksgata only at its proven places. Treat a milestone's year as "the road was there then". And do not use the counties' lines for old times where the text says that the old road lay elsewhere.

| Century | What is documented | How exact | Source |
|---|---|---|---|
| Prehistory and Viking Age | The road at Anundshög with rune stone and raised stones | "Prehistoric", no year | [RAÄ Västmanland](https://www.raa.se/app/uploads/2026/03/Vastmanland-U_riksintressen.pdf) |
| | The ford over the Sagån at Östanbro | Prehistoric and historic time | [RAÄ Uppsala](https://www.raa.se/app/uploads/2026/03/Uppsala-C_riksintressen.pdf) |
| | Kårarp-Galgbacken, hollow ways and rune stones, part of the Eriksgata | No year | [RAÄ Östergötland](https://www.raa.se/app/uploads/2022/06/E_riksintressen.pdf) |
| | Önnersta-Aspa, on the road Strängnäs-Nyköping | Used from at least the later Iron Age until 1941 | [Länsstyrelsen Södermanland](https://www.lansstyrelsen.se/download/18.2e0f9f621636c8440272f50b/1528782098775/d43_onnersta_penningby_kunskapsunderlag.pdf) |
| Middle Ages to 1400 | Viskastigen, from the coast of Halland to Västergötland | Prehistoric; "riksväg" from the Middle Ages; stops not listed | [RAÄ Västra Götaland](https://www.raa.se/app/uploads/2024/04/Vastra-Gotaland-O_riksintressen.pdf) |
| | Skara-Lödöse in the Mellby valley | "Medieval" | [RAÄ Västra Götaland](https://www.raa.se/app/uploads/2024/04/Vastra-Gotaland-O_riksintressen.pdf) |
| | Skalstuguvägen, Jämtland-Trøndelag | In use from the early Middle Ages | [RAÄ Jämtland](https://www.raa.se/app/uploads/2024/02/Jamtland-Z_riksintressen.pdf) |
| | Kustlandsvägen, round the Gulf of Bothnia | A riding road | [Länsstyrelsen Västerbotten](https://www.lansstyrelsen.se/download/18.8cd5a1b19362fb4fc23b09/1732539892878/V%C3%A4rdefulla%20v%C3%A4gmilj%C3%B6er%20i%20V%C3%A4sterbottens%20l%C3%A4n.pdf) |
| 1400s | Vreta-Stavsjö-Krokek over Kolmården | Road bank dated to the 1400s; still in use | [Länsstyrelsen Södermanland](https://www.lansstyrelsen.se/download/18.2e0f9f621636c8440272f521/1528782142481/d58_gamlavagen-vreta-krokek-kunskapsunderlag.pdf) |
| | Göta landsväg, Stockholm-Södertälje | First mentioned in 1494 | [Wikipedia](https://sv.wikipedia.org/wiki/Göta_landsväg) |
| 1500s | Nissastigen, Halmstad-Jönköping | Known in writing from the 1500s | [Wikipedia](https://sv.wikipedia.org/wiki/Nissastigen) |
| 1600s | Kustlandsvägen | Cart road to Luleå in 1668, to Torneå after 1690, finished 1696 | [Länsstyrelsen Västerbotten](https://www.lansstyrelsen.se/download/18.8cd5a1b19362fb4fc23b09/1732539892878/V%C3%A4rdefulla%20v%C3%A4gmilj%C3%B6er%20i%20V%C3%A4sterbottens%20l%C3%A4n.pdf) |
| | Falun-Hedemora | Road of the 1600s, milestone of 1652 | [Vi Bilägare](https://www.vibilagare.se/reportage/det-var-inte-battre-forr-2517) |
| | Karlskrona-Stockholm at Eriksmåla, and the Vissefjärda road | "The end of the 1600s" | [RAÄ Kalmar](https://www.raa.se/app/uploads/2022/06/H_riksintressen.pdf) |
| | Post Stockholm-Åland-Turku-Narva 1638; post round the Gulf 1645 | The year of the service, not of the road | [Postimuseo](https://www.postimuseo.fi/verkkonayttelyt/postitiet/en/1.html), [handbook of 1914](https://runeberg.org/sweden14/2/0647.html) |
| 1700s | Falun-Rättvik, about 50 km | The beginning of the 1700s | [RAÄ Dalarna](https://www.raa.se/app/uploads/2023/09/Dalarna-W_riksintressen.doc.pdf) |
| | Bridge Lejonströmsbron, Skellefteå | 1737 | [RAÄ Västerbotten](https://www.raa.se/app/uploads/2025/06/Vasterbotten-AC_riksintressen.pdf) |
| | Torsby-Östmark, Värmland | Milestones of 1767; same course as today | [Länsstyrelsen Värmland](http://ext-dokument.lansstyrelsen.se/Varmland/Dokumentarkiv/Kulturmiljo/Kulturvagar/vag_947.pdf) |
| | Askerydsvägen, Jönköping county | Milestones of 1779 | [RAÄ Jönköping](https://www.raa.se/app/uploads/2026/03/Jonkoping-F_riksintressen.pdf) |
| | Burträsk-Skellefteå | Finished 1781 | [Länsstyrelsen Västerbotten](https://www.lansstyrelsen.se/download/18.8cd5a1b19362fb4fc23b09/1732539892878/V%C3%A4rdefulla%20v%C3%A4gmilj%C3%B6er%20i%20V%C3%A4sterbottens%20l%C3%A4n.pdf) |
| 1800s | The road to Lycksele | Built 1826 | [Länsstyrelsen Västerbotten](https://www.lansstyrelsen.se/download/18.8cd5a1b19362fb4fc23b09/1732539892878/V%C3%A4rdefulla%20v%C3%A4gmilj%C3%B6er%20i%20V%C3%A4sterbottens%20l%C3%A4n.pdf) |
| | Skalstuguvägen, made a carriage road | Work 1815 to 1835, opened 1835 | [RAÄ Jämtland](https://www.raa.se/app/uploads/2024/02/Jamtland-Z_riksintressen.pdf), [Wikipedia](https://sv.wikipedia.org/wiki/Skalstuguv%C3%A4gen) |
| | Töre-Överkalix | Open 1852 | [Länsstyrelsen Västerbotten](https://www.lansstyrelsen.se/download/18.8cd5a1b19362fb4fc23b09/1732539892878/V%C3%A4rdefulla%20v%C3%A4gmilj%C3%B6er%20i%20V%C3%A4sterbottens%20l%C3%A4n.pdf) |
| | Malmö-Lund, toll road | Built 1852 | [Vi Bilägare](https://www.vibilagare.se/reportage/det-var-inte-battre-forr-2517) |
| | The coast road in Skellefteå | Lines, about 1900 | [Skellefteå](https://data-skelleftea.opendata.arcgis.com/datasets/b3b12f52941245b5aa29496f645fde88_250) |
| 1900s | Larger roads in Skellefteå | Lines, about 1960 | [Skellefteå](https://data-skelleftea.opendata.arcgis.com/datasets/b3b12f52941245b5aa29496f645fde88_260) |
| | Riksväg 1, Helsingborg-Stockholm | 1945 to 1962 are the years of the number, not of the road | [Wikipedia](https://sv.wikipedia.org/wiki/Riksväg_1,_Sverige) |
| | Motorways from Malmö-Lund on | 8 September 1953 and later, by stretch | [Wikipedia](https://sv.wikipedia.org/wiki/Motorv%C3%A4gar_i_Sverige) |

**Motorways.** Swedish Wikipedia lists 359 stretches of motorway and expressway, and 349 have a year, from 1953 to 2025. The road museum's historian confirms 1953 for the first one ([Vi Bilägare](https://www.vibilagare.se/reportage/det-var-inte-battre-forr-2517)). The list itself asks for better sources, and no list from Trafikverket was found. The stretches can be joined to today's lines by the names of their junctions, but each join needs a check. Scania also has Viabundus roads for 1350 to 1650, traced from a map of 1712. Halland, Blekinge and the rest of Sweden are not in that part of Viabundus.

### What must be traced, and from which maps

| Period | Map | State | Problem |
|---|---|---|---|
| 1600s | The land survey's maps, from 1628 on | Free to view; copyright claims withdrawn ([Lantmäteriet](https://www.lantmateriet.se/en/maps/historical-maps/)) | Over a million maps, not placed on the globe, read one at a time |
| 1600s | Bureus 1626 and Gripenhielm 1688 ([Wikipedia](https://sv.wikipedia.org/wiki/Carl_Gripenhielm)) | Not looked at | General maps, so the course will be rough |
| 1700s | Nordencreutz's road book of 1742 and Biurman's guide of 1743 ([Linnaeus och kartorna](https://sites.google.com/site/linnaeusochkartorna/abstract)) | Could not be opened by machine | **The best lead for the main roads and inns of Götaland and Svealand** |
| 1800s | Generalstabskartan, 1827 to 1971, 1:100,000 in the south and 1:200,000 in the north ([data portal](https://www.dataportal.se/en/datasets/778_39289)) | Scanned | Licence field says "nolicense" |
| 1859 to 1934 | Häradsekonomiska kartan, about 1,500 sheets placed on the globe ([Naturvårdsverket](https://www.naturvardsverket.se/verktyg-och-tjanster/kartor-och-karttjanster/historiska-kartor/)) | Can be downloaded | Småland, Öland, Gotland, Bohuslän and the north are missing; "nolicense" ([data portal](https://www.dataportal.se/en/datasets/778_39474)) |
| 1935 to 1978 | Ekonomiska kartan, 1:10,000 ([data portal](https://www.dataportal.se/en/datasets/778_39425)) | Scanned, placed on the globe | "nolicense" in the portal |

**The first step is a letter to Lantmäteriet.** It says that its open data in general are CC0 ([Lantmäteriet](https://lantmateriet.se/en/geodata/our-products/open-data)), but the national portal says "nolicense" for exactly these three series. Nothing traced from them should be published before this is answered in writing. After that, Generalstabskartan gives the whole country's main roads in the 1800s, and Häradsekonomiska kartan gives a finer course where it exists. A pilot of October 2026 did this for one corridor, Sjövik-Nossebro ([Zenodo](https://zenodo.org/records/23187826)). It read the map of the 1890s, and it checked today's roads against the map of the 1960s. For the 1700s, a person must open Biurman and Nordencreutz in a library or a browser.

Until then, a truthful Swedish map before 1800 shows short proven stretches, Kustlandsvägen as a dated road whose exact line is open outside Skellefteå, and Scania from 1350 to 1650. The rest is blank and marked as not documented.

## 5. What to import, what to ask for and what to leave alone

### Import: ranked by open licence, real lines and useful dates

| Rank | Dataset | Why | First check |
|---|---|---|---|
| 1 | [Europe 1956 to 2012 (INFPSE)](https://doi.org/10.7910/DVN/INFPSE) | CC0, a whole continent, six dates | A person must download it in a browser |
| 2 | [GRIP4, the field `gp_rsy`](https://zenodo.org/records/6420961) | Already stored; replaces every guessed year | Show it as "on a map of" |
| 3 | [Dutch motorways](https://www.nationaalgeoregister.nl/geonetwork/srv/api/records/d707c2fa-0aaf-4122-88f5-31c0852a4c1d) | Public domain, lines and a day for all 468 stretches | The days come from Dutch Wikipedia |
| 4 | [Polish fast roads (HiRoN-PL)](https://zenodo.org/records/19570041) | CC BY 4.0, lines and days, mostly from the road authority | OpenStreetMap's share-alike licence may apply |
| 5 | [VIA-TARIQ, Levant 650 to 1517](https://doi.org/10.5281/zenodo.21981430) | CC BY 4.0, four periods, certainty for each line | Show the certainty |
| 6 | [Gough Map roads](https://archaeologydataservice.ac.uk/archives/collections/view/1007268/) | CC BY 4.0, the best medieval roads of England | Leave out 11 stretches without proof and the River Witham |
| 7 | [Tang roads](https://doi.org/10.57760/sciencedb.587), [Han roads](https://doi.org/10.57760/sciencedb.611), [travellers 1218 to 1353](https://doi.org/10.57760/sciencedb.622), [Beijing-Tibet](https://doi.org/10.57760/sciencedb.j00001.01789) | CC BY or CC BY-SA; the Tang set has years for each road | Free login needed |
| 8 | [Dutch roads of 1850](https://nationaalgeoregister.nl/geonetwork/srv/api/records/322bd4e0-1575-4458-bbc3-a06542b224a6) | Public domain, 8,569 real courses | None |
| 9 | [Cassini roads of France](https://doi.org/10.7910/DVN/28674) | Open under each of its three stated licences | Leave out the invented links inside towns |
| 10 | [Iberia about 1850](https://fabricadesites.fcsh.unl.pt/mercator-e/results-2/xixth-century-roads/) and [Villuga 1546](https://zenodo.org/records/8239461) | CC BY 4.0 | Villuga's course between stops is rebuilt |
| 11 | [Protected roads of Norway](https://kartkatalog.geonorge.no/metadata/c72906a0-2bc2-41d7-bea2-c92d368e3c49) | NLOD 1.0, official years | Join by the ids in the road file |
| 12 | [Historic roads of Switzerland](https://ckan.opendata.swiss/dataset/bundesinventar-der-historischen-verkehrswege-der-schweiz-ivs) | Open terms, surveyed in the field | Years must be read from names and PDFs |
| 13 | [Galicia](https://data.mendeley.com/datasets/j9mvw2zwgf/2), [south-west Finland](https://zenodo.org/records/10982101), [Kenya](https://www.trr228db.uni-koeln.de/search/view.php?doiID=37), [Skellefteå](https://data-skelleftea.opendata.arcgis.com/datasets/b3b12f52941245b5aa29496f645fde88_250) | CC BY 4.0, one snapshot each | Find the sheet years for Galicia; 260 of the Kenyan maps have no year of publication or source ([paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC12228767/)) |
| 14 | [Dated Latin inscriptions (LIRE)](https://zenodo.org/records/8431452) | CC BY 4.0; milestones say "kept up in this year" | Points, to be joined to Roman roads |
| 15 | [Ming courier routes](https://doi.org/10.7910/DVN/SB8ZTM) and [China's road maps](https://doi.org/10.7910/DVN/FAZJE4) | CC0 | Look inside first: what years, and are the lines real courses? |
| 16 | [OpenHistoricalMap](https://www.openhistoricalmap.org/) | Already stored; many dated roads | 36 % of its motorway pieces carry the ODbL. A start can be a new number, or the first map that shows the road |

**A warning about OpenStreetMap's licence, the ODbL.** It asks that a database made from it carries the same licence. In OpenHistoricalMap, 36 % of the motorway pieces and 37 % of the primary ones name this licence. The atlas's record of that source said so only for secondary roads, and was corrected with this report. The atlas takes only years from these roads, and gives credit. Whether that is enough must be decided before more is published.

**Old maps in the public domain** are the next step for the rest of the world. The US Army maps cover large areas, and the University of Texas says of most of its scans that "No permissions are needed to copy them" ([Texas](https://guides.lib.utexas.edu/maps/faq)). A free tool, HIRONEX, tests whether a road of today is on an old map ([GitHub](https://github.com/johannesuhl/hironex)). Its best score was 0.95 out of 1 on American maps ([paper](https://arxiv.org/abs/2202.04883)). So some answers will be wrong, and unsure roads should stay undated. It also cannot find roads that have vanished.

### Needs permission, or a person who opens the page

| Dataset | What it would give | What is needed |
|---|---|---|
| [Generalstabskartan and the two other Swedish series](https://www.dataportal.se/en/datasets/778_39289) | Sweden's main roads from the 1800s on | Written licence from Lantmäteriet |
| [Värmland's 25 roads](https://ext-geodata-lokala-visning.lansstyrelsen.se/arcgis/rest/services/LSTS/LstS_Kultur_faktaunderlag_ext/MapServer/1) | Lines with a history for each | Licence from the county |
| [Västerbotten's 312 roads](https://www.lansstyrelsen.se/download/18.8cd5a1b19362fb4fc23b09/1732539892878/V%C3%A4rdefulla%20v%C3%A4gmilj%C3%B6er%20i%20V%C3%A4sterbottens%20l%C3%A4n.pdf) | A map file of 2001 that was never published | Ask the county for the file |
| [Paved roads of Lower Saxony](https://www.landesgeschichte.uni-goettingen.de/chausseen/index.html) | 165 lines with begin and end of building; the best of its kind in Germany | The licence field is empty ([record](https://uni-goe.maps.arcgis.com/sharing/rest/content/items/ed5a31bfbf49471e94505805e0fbf129)); ask the authors in Göttingen |
| [Turnpikes of England and Wales, 1667 to 1892](https://www.campop.geog.cam.ac.uk/research/occupations/datasets/catalogues/documentation/turnpikeroads16671892.pdf) | Every turnpike, and which roads were new | No licence stated; open [openICPSR](https://www.openicpsr.org/openicpsr/project/195126) in a browser and write to Cambridge |
| [US interstates (PR-511)](https://www.nber.org/research/data/transportation-economics-21st-century-highway-data) | Opening month by stretch | No licence stated; ask NBER. It has no lines |
| [Japan's expressways](https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-N06-2025.html) | Lines and opening year | The years are non-commercial as a time series; ask the ministry |
| [UK motorways, roads.org.uk](https://www.roads.org.uk/motorway/chronology) | The day for 383 stretches | Under copyright; ask Chris Marshall |
| [Russian post roads, 1820 to 1827](https://doi.org/10.7910/DVN/C5XFMK) | The only line set found for Russia before railways | Own terms, not read |
| [Spanish American mail routes, 1745 to 1808](https://doi.org/10.7910/DVN/W4C9H7) | The best lines for colonial Spanish America | Own terms, not read; the project says "for non-commercial use" ([HGIS](https://www.hgis-indias.net/)) |
| [Michelin roads, 1910 to 1930](https://zenodo.org/records/23155976) | Roads of France about 1910 and 1930, and of Britain about 1930 | Closed files; licences disagree (section 6) |
| [Italian roads of 1863, 1904, 1910](https://doi.org/10.3886/E208163V4) | The only set found for Italy | Page refused; licence not seen |
| [Fuzhou-Hangzhou post road](https://gis.sinica.edu.tw/prj/courier_ways/) | Probably the most careful drawing of a Chinese post road | No licence; ask Academia Sinica |
| [Habsburg military surveys](https://maps.arcanum.com/en/) | The courses for the whole empire | Terms could not be read |
| [al-Thurayya, early Islamic roads](https://github.com/althurayya/althurayya.github.io) | 2,053 lines, 9th and 10th centuries | Taken from an atlas of 1983 in copyright |
| [Roads of 15 African countries, 1970 to 2008](https://datacatalog.worldbank.org/search/dataset/0039083/farther-on-down-the-road-transport-costs-trade-and-urban-growth) | CC BY 4.0, 91.8 MB | Only somebody to look at what is in it |
| [Historic trails of the United States](https://www.nps.gov/orgs/1453/gis-data.htm) | Lines of the great trails, such as the Santa Fe Trail | No licence named, and the line "does not always coincide with historic trail trace" ([NPS](https://irma.nps.gov/DataStore/Reference/Profile/2238913)) |
| [Inca roads of Peru](https://qhapaqnan.cultura.pe/trabajomultidisciplinario/reconocimiento-al-gran-camino-inca) | 11,378 km registered in the field | No open file; ask the ministry of culture |

### Do not use

| Dataset | Why not |
|---|---|
| [CHRONEX-US](https://api.datacite.org/dois/10.6084/m9.figshare.28644674.v1) | Its years are "model-based construction epoch estimates". That is guessing, although the backlog proposes it |
| [Old World Trade Routes](http://www.ciolek.com/OWTRAD/DATA/oddda-africa.html) | Non-commercial, and it links places with straight lines ([ICOMOS](http://www.icomos.org/images/mediatheque/ICOMOS_WHThematicStudy_SilkRoads_final_lv_201406.pdf)) |
| [European Motorways 1920-2020 (V&A)](https://github.com/StudioFolder/european-motorways) | One year for whole roads: Italy's A1, opened from 1958 to 1964, is one line dated 1962 |
| [French post roads, 1632 to 1833](https://zenodo.org/records/11196161), as lines | Drawn "as the crow flies" ([data paper](https://journals.openedition.org/cybergeo/41791)). Good as a list |
| [Cambridge sets of 1571 and 1675 to 1682](https://www.campop.geog.cam.ac.uk/research/occupations/datasets/catalogues/transport/) | Straight lines between towns |
| [Africa from Michelin maps, Princeton](https://maps.princeton.edu/catalog/princeton-ft849114b) | In copyright, non-commercial, and lines can lie kilometres off |
| [Africa 1966 and 1990, Müller-Crepon](https://pmc.ncbi.nlm.nih.gov/articles/PMC7797612) | Non-commercial, from very small maps |
| [CHGIS version 6](https://chgis.fas.harvard.edu/data/chgis/v6/) | No redistribution, and no old roads in it |
| [IEG maps of Germany 1848](https://www.ieg-maps.uni-mainz.de/impressum.htm) | For personal use only |
| [Desert Networks model](https://zenodo.org/records/4291876) and [ORBIS](https://orbis.stanford.edu/) | Models of travel, not finds |
| [WikiSara's French imperial roads](https://routes.fandom.com/fr/wiki/Route_impériale_française) | Non-commercial text ([licence](https://www.fandom.com/fr/licensing-fr)); its years are of the numbering |
| [Spain's drove roads](https://www.miteco.gob.es/es/biodiversidad/servicios/banco-datos-naturaleza/informacion-disponible/vias_pecuarias_descargas.html), for old dates | Shows today's register, without years |
| [Satellite years of settlement](https://geoservice.dlr.de/web/datasets/wsf_evo) | They date buildings, not a road between towns |
| [gROADS](https://catalog.data.gov/dataset/global-roads-open-access-data-set-version-1-groadsv1) | No licence stated; GRIP4 is newer and says more |
| [DARMC Roman roads](https://api.datacite.org/dois/10.7910/DVN/TI0KAU) | Own terms; older and coarser than Itiner-e |
| [Wikidata](https://query.wikidata.org/) | Too thin: 548 dated items among 3,011 motorways |

## 6. Conflicts between sources, and gaps by region

### Where the notes or sources disagree

| Subject | One says | Another says | What to do |
|---|---|---|---|
| Licence of the Michelin roads 1910 to 1930 | CC BY 4.0, in two records ([first](https://zenodo.org/records/19681266)), [second](https://zenodo.org/records/22202057) | "CCBY 4.0 NC" and "not to be circulated", in the newest ([third](https://zenodo.org/records/23155976)) | Do not use without written leave; no files are public |
| Licence of Itiner-e's fixed version | None named on Zenodo ([Zenodo](https://zenodo.org/records/17122148)) | CC BY 4.0 in the public register ([DataCite](https://api.datacite.org/dois/10.5281/zenodo.17122148)) | The live site also says CC BY 4.0; a fixed version may be used once a person has checked |
| Licence of the Cassini roads | CC0 ([DataCite](https://api.datacite.org/dois/10.7910/DVN/28674)) | CC BY 4.0 ([INRAE](https://geodata.inrae.fr/geonetwork/srv/api/records/f88e75b3-07ca-4203-8951-95fd5979814c)), CC BY 2.0 ([project site](https://geohistoricaldata.github.io)) | Give credit, which fits all three |
| Licence of GRIP4 | CC0 ([project site](https://www.globio.info/download-grip-dataset)) | CC BY 4.0 ([Zenodo](https://zenodo.org/records/6420961)) | Give credit |
| Licence of Viabundus | CC BY from version 2.1 ([Zenodo](https://doi.org/10.5281/zenodo.25012263)) | An older record has CC BY in one field and CC BY-SA in its text ([Zenodo](https://zenodo.org/records/16611998)) | Use 2.1 |
| Ekonomiska kartan | "nolicense" ([data portal](https://www.dataportal.se/en/datasets/778_39425)) | "Open data under CC0" ([pilot project](https://zenodo.org/records/23187826)) | Ask Lantmäteriet |
| The European set's map of "1990" | 1990 ([record](https://api.datacite.org/dois/10.7910/DVN/INFPSE)) | The road atlas used was of 1993 ([Stelder 2013](https://www.econstor.eu/bitstream/10419/124048/1/ERSA2013_00800.pdf)) | Look in the files before a year goes on the map |
| Göta landsväg, bridge at Fittja | 1663 in the text | 1633 in a caption of the same page ([Wikipedia](https://sv.wikipedia.org/wiki/Göta_landsväg)) | Leave the year open |
| Via Flaminia | 220 BCE, the censor Flaminius ([EB 1911](https://en.wikisource.org/wiki/1911_Encyclop%C3%A6dia_Britannica/Flaminia,_Via)) | The consul of 187 BCE ([Strabo](https://penelope.uchicago.edu/Thayer/E/Roman/Texts/Strabo/5A*.html)) | Use 220 and name the other |
| Via Aurelia | Date "unknown" ([EB 1911](https://en.wikisource.org/wiki/1911_Encyclop%C3%A6dia_Britannica/Aurelia,_Via)) | 241 BCE ([Itiner-e](https://itiner-e.org/)) | No year |
| Via Egnatia after Rome | In use "over the centuries" | Its western part fell into disuse from the 8th century and was secure again in 1018. Both notes cite the same page ([Greek ministry of culture](https://culturalegnatia.culture.gov.gr/en/the-via-egnatia-through-the-ages/)) | Read the page again; treat the west separately |
| First German paved road | 1753 ([Wikipedia](https://en.wikipedia.org/wiki/Chaussee)) | Karlsruhe-Pforzheim finished in 1748 ([Baer 1878](http://g-boll.de/Geschichte/Literatur/Chronik_ueber_Strassenbau_und_Strassenverkehr.pdf)) | Use the chronicle for Baden |
| St Petersburg-Warsaw, Lithuanian part | Built 1830 to 1835 ([Girkus and Lukoševičius](https://epublications.vu.lt/object/elaba:3475501/3475501.pdf)) | Only being prepared in 1834 ([Rutkowski](https://www.sjsutst.polsl.pl/archives/2018/vol100/165_SJSUTST100_2018_Rutkowski.pdf)) | No exact year |
| Bernina pass road | 1864 ([IVS](https://data.geo.admin.ch/ch.astra.ivs-nat/PDF/GR00631000.pdf)) | 1866 ([Historisches Lexikon der Schweiz](https://hls-dhs-dss.ch/de/articles/007963/)) | Give both |
| Brenner road | 1777 ([Austria-Forum](https://austria-forum.org/af/AustriaWiki/Brennerpass)) | 1772 ([IVS](https://data.geo.admin.ch/ch.astra.ivs-nat/PDF/VS00010400.pdf)) | Give both |
| First French motorway | 1946 ([Wikipedia](https://fr.wikipedia.org/wiki/Autoroute_A13_%28France%29)) | 1941 ([WikiSara](https://routes.fandom.com/fr/wiki/Autoroute_française_A13)) | Find an official source |
| Italy's roads in Ethiopia | Main parts done before the rains of 1936 ([Bertazzini](https://www.lse.ac.uk/asset-library/information/wp272.pdf)) | Ordered in May 1936, due by the end of 1938 ([Guaralda](https://qattara.it/files/foto/download/it/351_vie-dell'impero.pdf)) | No exact year |
| Great North Road, New South Wales | Finished 1836 ([conservation plan](https://www2.environment.nsw.gov.au/sites/default/files/old-great-north-road-conservation-management-plan-2022.pdf)) | 1829 ([RTA history](https://www.transport.nsw.gov.au/system/files/media/documents/2023/thematic-history-rta2006.pdf)) | Give both |
| Tea Horse Road | "No open line data were found" (East Asia notes) | A CC0 line set exists (worldwide notes) ([Harvard Dataverse](https://doi.org/10.7910/DVN/VJHPVK)) | It has no dates, so not usable as dated roads yet |
| Karakoram Highway | Left out: three different years, none opened (East Asia notes) | Finished 1979, open to all 1986 (Middle East notes) ([Wikipedia](https://en.wikipedia.org/wiki/Karakoram_Highway)) | Say which event the year means |

One technical trap: the files write 312 BCE as -312. The atlas counts with a year zero, where 312 BCE is -311. **An import must add 1 to every year BCE.**

### Gaps by region

| Region | What is missing |
|---|---|
| Sweden | Main roads of the 1600s and 1700s with stops; any official list of motorway openings |
| Norway, Finland, Iceland, Baltic | Finland outside the south-west; courses in Iceland; licences of Baltic map scans |
| Britain and Ireland | Turnpikes of Scotland and most of Wales; any line set for Ireland; ends of roads |
| France, Low Countries | Years for each royal road; Belgian paved roads as lines |
| Spain, Portugal, Italy | The paved network of 1750 to 1850 as a file; Italian post roads and drove roads; many motorways |
| Germany, central Europe | Lines for Prussia, Saxony, Bohemia and Hungary; German motorways before 1945 and after 1970 as an official list |
| Balkans, Ukraine, Belarus, Russia | Almost everything dated outside a few roads; the Petersburg-Moscow road's exact years |
| Roman Empire | Years for most roads; ends in North Africa and Gaul; Sicily, Sardinia, Cyprus, Crete, Raetia, Noricum and Mauretania were not researched |
| Middle East, Central Asia, North Africa | Open lines outside the Levant; Ottoman, Safavid and Saharan roads; French roads of Algeria 1830 to 1900 |
| Africa south of the Sahara | Any set with years of building; German, Portuguese and most French and Belgian colonies. World Bank reports are the best source of years ([World Bank](https://documents.worldbank.org/)) |
| China, Mongolia | Song roads, the whole Tang empire, Zhou roads; which maps the CC0 files really hold |
| Japan, Korea, Taiwan | Any open line of the old roads; Japan's official maps of 114 historic roads need leave ([Agency for Cultural Affairs](https://www.bunka.go.jp/seisaku/bunkazai/shokai/kinenbutsu/rekishinomichi/index.html)) |
| South and Southeast Asia | All lines before today; years for the Mughal roads; when Angkor's roads ended ([Hendrickson 2010](https://faculty.washington.edu/plape/citiesaut11/readings/Hendrickson--angkor%20roads-Antiquity.pdf)) |
| Australia, New Zealand, Pacific | Colonial roads outside New South Wales; lines of Aboriginal routes; old roads of Polynesia |
| The Americas | Inca, Maya and Chaco roads as open lines; any dataset for Canada, Mexico, Central America, the Caribbean and Brazil |

## Conclusion

The problem is not that the atlas chose the wrong roads. It is that one line has been asked to say three things at once: where a road ran, when it was built and when it ended. Sources almost never know all three. If each line carries its own kind of proof ("opened", "on the map of", "in use in this period") and its own source, the atlas can stop guessing without going empty in Europe, the Levant and parts of China.

The cheapest honest step is already on the disk: show GRIP4's roads by the year of their source, and take the guesses out. The best next step needs one person and a browser, to fetch the European set and open the pages that refuse machines. For Sweden, one letter to Lantmäteriet decides whether the main roads of the 1800s can be drawn at all. The end of roads will stay the blank spot, and the map should say so.
